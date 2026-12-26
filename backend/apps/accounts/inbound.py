"""Vérification du numéro par « SMS inversé » (OTP_MODE=inbound).

L'app affiche un code ; c'est l'utilisateur qui l'envoie par SMS au numéro BRICOOL. Le téléphone
qui reçoit (SMS Gateway for Android) prévient le serveur par un appel HTTPS signé.
BRICOOL n'envoie donc aucun SMS.

Limite connue : le numéro d'expéditeur d'un SMS peut être falsifié par un attaquant équipé.
C'est moins sûr qu'un code envoyé (voir docs/sms-inverse.md).
"""
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from datetime import timedelta

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import InboundVerification
from .sms import format_phone

logger = logging.getLogger("ttb.sms")

# un SMS plus ancien est ignoré : un appel enregistré ne peut pas être rejoué plus tard
MAX_AGE_SECONDS = 15 * 60


class InboundNotConfigured(Exception):
    pass


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def configured() -> bool:
    return bool(settings.OTP_INBOUND_NUMBER and settings.OTP_INBOUND_SIGNING_KEY)


def start(phone, purpose):
    """Prépare une vérification ; le jeton n'est connu que de l'appareil qui l'a demandée."""
    if not configured():
        logger.error("OTP_MODE=inbound : OTP_INBOUND_NUMBER ou OTP_INBOUND_SIGNING_KEY est vide")
        raise InboundNotConfigured
    token = secrets.token_urlsafe(32)
    code = "".join(secrets.choice("0123456789") for _ in range(6))
    InboundVerification.objects.create(
        phone=phone, purpose=purpose, code=code, token_hash=_hash(token),
        expires_at=timezone.now() + timedelta(seconds=settings.OTP_INBOUND_TTL_SECONDS),
    )
    return {
        "mode": "inbound",
        "token": token,
        "code": code,
        "send_to": settings.OTP_INBOUND_NUMBER,
        "sms_body": f"BRICOOL {code}",
        "expires_in": settings.OTP_INBOUND_TTL_SECONDS,
    }


def find(token):
    """Vérification encore utilisable pour ce jeton, ou None."""
    return InboundVerification.objects.filter(
        token_hash=_hash(token), consumed_at__isnull=True, expires_at__gt=timezone.now()
    ).first()


def consume(verification):
    """Une vérification n'ouvre qu'une session, même avec deux appels simultanés."""
    return bool(
        InboundVerification.objects.filter(
            pk=verification.pk, verified_at__isnull=False, consumed_at__isnull=True
        ).update(consumed_at=timezone.now())
    )


def receive(sender, message):
    """Traite un SMS reçu. Renvoie True s'il valide un numéro."""
    # un expéditeur alphanumérique (« Banque », « A0555… ») n'est jamais un numéro d'abonné
    if not re.fullmatch(r"\+?[0-9 ]{9,20}", sender or ""):
        return False
    codes = re.findall(r"(?<![0-9])[0-9]{6}(?![0-9])", message or "")
    if not codes:
        return False
    now = timezone.now()
    return bool(
        InboundVerification.objects.filter(
            phone=format_phone(sender, "e164"), code__in=codes, verified_at__isnull=True, expires_at__gt=now
        ).update(verified_at=now)
    )


def signature_ok(body, timestamp, signature):
    key = settings.OTP_INBOUND_SIGNING_KEY
    if not (key and timestamp and signature):
        return False
    expected = hmac.new(key.encode(), body + timestamp.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.lower().encode())


def is_recent(timestamp):
    try:
        return abs(time.time() - int(timestamp)) <= MAX_AGE_SECONDS
    except (TypeError, ValueError):
        return False


@csrf_exempt
@require_POST
def webhook(request):
    """Appelé par SMS Gateway for Android à chaque SMS reçu (événement `sms:received`).

    Le téléphone transmet TOUS ses SMS : ceux qui ne valident rien ne sont ni gardés ni journalisés.
    """
    if not configured():  # ni SMS inversé, ni secours quand le budget de SMS est épuisé
        return HttpResponse(status=404)
    if not signature_ok(request.body, request.headers.get("X-Timestamp"), request.headers.get("X-Signature")):
        logger.warning("SMS reçu refusé : signature invalide")
        return HttpResponse(status=403)
    if not is_recent(request.headers.get("X-Timestamp")):
        # appel rejoué ou SMS arrivé trop tard (son code a expiré) : ignoré, sans le renvoyer en boucle
        logger.warning("SMS reçu ignoré : trop ancien")
        return JsonResponse({"ok": True})
    try:
        data = json.loads(request.body)
        payload = data.get("payload") or {}
        if data.get("event") == "sms:received" and receive(str(payload.get("sender") or ""), str(payload.get("message") or "")):
            logger.info("Numéro validé par SMS reçu")
    except (ValueError, AttributeError):
        return HttpResponse(status=400)
    # toujours 200 : sinon le téléphone renverrait ses SMS personnels pendant deux jours
    return JsonResponse({"ok": True})
