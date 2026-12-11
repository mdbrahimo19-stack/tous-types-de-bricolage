"""Anti-complicité entre artisan et client.

- Points rendus : au plus REFUNDS_PER_MONTH par artisan sur 30 jours, et jamais deux fois
  pour le même couple client / artisan (fausses annulations pour travailler hors de l'app).
- Faux avis : demande faite chez l'artisan lui-même, ou client sur le même téléphone.
- Chaque cas devient un « comportement suspect » dans l'admin, avec un e-mail à l'administrateur.
"""
import hashlib
import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError
from django.utils import timezone

from apps.billing.models import PointEntry
from apps.locations.geo import distance_m

from .models import DeviceSighting, Mission, SuspiciousEvent

logger = logging.getLogger("ttb.marketplace")


def flag(kind, *, provider, client=None, mission=None, details=""):
    """Enregistre un comportement suspect et prévient l'administrateur par e-mail."""
    event = SuspiciousEvent.objects.create(
        kind=kind, provider=provider, client=client, mission=mission, details=details[:2000],
    )
    to = settings.PAYMENTS_NOTIFY_EMAIL
    if to:
        lines = [
            f"Comportement suspect : {event.get_kind_display()}",
            "",
            f"Artisan : {provider.full_name or '—'} ({provider.phone})",
        ]
        if client:
            lines.append(f"Client : {client.full_name or '—'} ({client.phone})")
        if mission:
            lines.append(f"Mission : #{mission.id} « {mission.request.title} »")
        lines += ["", details, "", "Admin : /admin/marketplace/suspiciousevent/?resolved__exact=0"]
        try:
            send_mail(f"BRICOOL — {event.get_kind_display()} — {provider.phone}", "\n".join(lines), None, [to])
        except Exception:  # l'e-mail ne doit jamais bloquer l'action de l'utilisateur
            logger.exception("E-mail d'alerte non envoyé (événement %s)", event.pk)
    return event


# ---------------------------------------------------------------------------
#  Points rendus
# ---------------------------------------------------------------------------
def refund_refusal(mission):
    """Raison de refuser le remboursement des points (None = remboursement autorisé)."""
    same_pair = Mission.objects.filter(
        provider_id=mission.provider_id, request__client_id=mission.request.client_id,
        points_refunded_at__isnull=False,
    ).exclude(pk=mission.pk).exists()
    if same_pair:
        return SuspiciousEvent.Kind.SAME_PAIR
    since = timezone.now() - timedelta(days=30)
    recent = PointEntry.objects.filter(
        kind=PointEntry.Kind.REFUND, account__provider__user_id=mission.provider_id, created_at__gte=since,
    ).count()
    if recent >= settings.REFUNDS_PER_MONTH:
        return SuspiciousEvent.Kind.REFUND_LIMIT
    return None


REFUSAL_DETAILS = {
    SuspiciousEvent.Kind.SAME_PAIR: "Ce client a déjà annulé une mission avec cet artisan : "
                                    "points non rendus (possible travail hors de l'application).",
    SuspiciousEvent.Kind.REFUND_LIMIT: "Trop de remboursements de points en 30 jours : points non rendus.",
}


def check_refund(mission, reason):
    """True si les points peuvent être rendus ; sinon enregistre l'alerte et renvoie False."""
    refusal = refund_refusal(mission)
    if refusal is None:
        return True
    flag(refusal, provider=mission.provider, client=mission.request.client, mission=mission,
         details=f"{reason}. {REFUSAL_DETAILS[refusal]}")
    return False


# ---------------------------------------------------------------------------
#  Même téléphone / faux avis
# ---------------------------------------------------------------------------
def device_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def remember_device(user, token):
    try:
        DeviceSighting.objects.update_or_create(user=user, device_hash=device_hash(token))
    except IntegrityError:  # enregistré en même temps par une autre requête
        pass


def same_device(user_a, user_b):
    hashes = DeviceSighting.objects.filter(user=user_a).values("device_hash")
    return DeviceSighting.objects.filter(user=user_b, device_hash__in=hashes).exists()


def fake_review_reason(mission):
    """Pourquoi cet avis est peut-être faux (texte), ou None."""
    provider = mission.provider
    if same_device(provider, mission.request.client):
        return "Le client utilise le même téléphone que l'artisan."
    profile = getattr(provider, "provider_profile", None)
    req = mission.request
    if profile is not None:
        meters = distance_m(req.latitude, req.longitude, profile.latitude, profile.longitude)
        if meters is not None and meters <= settings.FAKE_REVIEW_RADIUS_M:
            return f"La demande a été faite à {round(meters)} m de l'adresse de l'artisan."
    return None
