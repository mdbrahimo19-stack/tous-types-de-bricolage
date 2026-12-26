"""Génération et vérification des codes OTP (flow maison).

Protection contre le « pompage de SMS » (chaque SMS est payé par BRICOOL) :
numéros mobiles algériens seulement, limites par numéro (heure, jour, codes jamais utilisés)
et budget total par jour, avec alerte par e-mail.
"""
import logging
import math
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils import timezone

from .models import PhoneOTP
from .sms import SMSError, send_sms


def _generate_code(length: int | None = None) -> str:
    length = length or settings.OTP_LENGTH
    return "".join(secrets.choice("0123456789") for _ in range(length))


def issue_otp(phone, purpose: str):
    """Crée un OTP, envoie le SMS, renvoie (otp, code_en_clair).

    Lève `SMSError` si le SMS n'a pas pu partir : le code est alors supprimé,
    pour qu'aucun code « fantôme » (jamais reçu) ne reste valable.
    """
    code = _generate_code()
    otp = PhoneOTP.objects.create(
        phone=phone,
        code_hash=make_password(code),
        purpose=purpose,
        expires_at=PhoneOTP.default_expiry(),
    )
    try:
        send_sms(str(phone), f"BRICOOL : votre code de vérification est {code}")
    except SMSError:
        otp.delete()
        raise
    return otp, code


logger = logging.getLogger("ttb.sms")

# un numéro qui demande des codes sans jamais les utiliser est bloqué pendant cette durée
UNUSED_WINDOW = timedelta(days=7)


def is_algerian_mobile(phone) -> bool:
    """+213 5…, 6… ou 7… (9 chiffres) : jamais de SMS vers l'étranger ni vers un fixe."""
    national = str(phone.national_number)
    return phone.country_code == 213 and len(national) == 9 and national[0] in "567"


def _wait(codes, limit, window) -> int:
    """Secondes à attendre si `limit` codes ou plus sont dans la fenêtre (le plus récent d'abord)."""
    start = timezone.now() - window
    blocking = codes.filter(created_at__gt=start).order_by("-created_at").values_list(
        "created_at", flat=True)[limit - 1:limit].first()
    return max(1, int((blocking - start).total_seconds())) if blocking else 0


def seconds_before_next_otp(phone) -> int:
    """0 si un code peut être envoyé à ce numéro, sinon le nombre de secondes à attendre."""
    codes = PhoneOTP.objects.filter(phone=phone)
    return max(
        _wait(codes, settings.OTP_PER_PHONE_HOUR, timedelta(hours=1)),
        _wait(codes, settings.OTP_PER_PHONE_DAY, timedelta(days=1)),
        # un vrai utilisateur recopie son code ; un robot en demande sans jamais les utiliser
        _wait(codes.filter(consumed_at__isnull=True), settings.OTP_UNUSED_MAX, UNUSED_WINDOW),
    )


def _sent_today() -> int:
    midnight = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return PhoneOTP.objects.filter(created_at__gte=midnight).count()


def daily_budget_reached() -> bool:
    """Plafond total de SMS du jour atteint (toute l'application). 0 = pas de plafond."""
    return settings.OTP_DAILY_BUDGET > 0 and _sent_today() >= settings.OTP_DAILY_BUDGET


def alert_if_budget_low():
    """Prévient l'équipe une fois par jour à 80 % du budget, puis une fois quand il est épuisé."""
    budget = settings.OTP_DAILY_BUDGET
    if budget <= 0:
        return  # pas de plafond choisi : pas d'alerte
    sent = _sent_today()
    day = timezone.localdate().isoformat()
    for step, threshold, text in (
        ("80", math.ceil(budget * 0.8), "80 % du budget de SMS du jour sont utilisés"),
        ("100", budget, "le budget de SMS du jour est épuisé : plus aucun SMS ne part jusqu'à minuit"),
    ):
        if sent >= threshold and cache.add(f"otp-budget-alert:{day}:{step}", 1, 2 * 24 * 3600):
            to = settings.OTP_ALERT_EMAIL or settings.PAYMENTS_NOTIFY_EMAIL
            body = (
                f"BRICOOL : {text} ({sent} sur {budget}).\n\n"
                "Si vous n'attendiez pas autant d'inscriptions, quelqu'un essaie peut-être de vider votre "
                "crédit SMS. Les limites protègent déjà votre crédit ; vous pouvez changer le budget avec "
                "OTP_DAILY_BUDGET."
            )
            logger.warning("Budget SMS : %s (%s/%s)", text, sent, budget)
            if to:
                try:
                    send_mail(f"BRICOOL — {text}", body, None, [to])
                except Exception:  # l'alerte ne doit jamais empêcher l'envoi du code
                    logger.exception("Alerte budget SMS : e-mail non envoyé")


def verify_otp(phone, code: str, purpose: str) -> bool:
    """Vérifie le dernier OTP non consommé pour (phone, purpose)."""
    otp = (
        PhoneOTP.objects
        .filter(phone=phone, purpose=purpose, consumed_at__isnull=True)
        .order_by("-created_at")
        .first()
    )
    if otp is None or not otp.is_valid:
        return False

    if check_password(code, otp.code_hash):
        now = timezone.now()
        otp.consumed_at = now
        otp.save(update_fields=["consumed_at"])
        # numéro prouvé : les anciens codes restés sans suite (SMS en retard…) ne comptent plus comme abus
        PhoneOTP.objects.filter(phone=phone, consumed_at__isnull=True).update(consumed_at=now)
        return True

    otp.attempts += 1
    otp.save(update_fields=["attempts"])
    return False
