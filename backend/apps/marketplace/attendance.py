"""« L'artisan est-il venu ? » : le client témoigne quand l'artisan n'a pas confirmé son arrivée par GPS.

Un « non » annule la mission (le client peut republier), prévient l'administrateur et compte
une absence. À NO_SHOW_SUSPEND_AT absences, l'artisan est remis « en attente » de vérification :
il ne reçoit plus de demandes jusqu'à la décision de l'administrateur.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import ProviderProfile

from .models import Mission, Quote, ServiceRequest
from .notifications import notify

logger = logging.getLogger("ttb.marketplace")

WAITING = (Mission.Status.PLANNED, Mission.Status.CONFIRMED)


def question_open(mission, now=None):
    """Le client peut-il répondre « venu / pas venu » ?"""
    now = now or timezone.now()
    return (
        mission.status in WAITING
        and mission.arrived_at is None
        and mission.client_says_came is None
        and mission.scheduled_at is not None
        and now >= mission.scheduled_at
    )


def ask_due():
    """Envoie la question aux clients dont le rendez-vous est passé sans arrivée confirmée."""
    limit = timezone.now() - timedelta(minutes=settings.ATTENDANCE_ASK_AFTER_MINUTES)
    due = Mission.objects.filter(
        status__in=WAITING, arrived_at__isnull=True, client_says_came__isnull=True,
        attendance_asked_at__isnull=True, scheduled_at__lte=limit,
    ).select_related("request__client")
    sent = 0
    for mission in due:
        # marque d'abord : jamais deux fois la même question, même si deux planificateurs tournent
        if not Mission.objects.filter(pk=mission.pk, attendance_asked_at__isnull=True).update(
            attendance_asked_at=timezone.now()
        ):
            continue
        notify(
            mission.request.client, "attendance_question", "L'artisan est-il venu ?",
            f"Rendez-vous pour « {mission.request.title} » : dites-nous si l'artisan est bien venu.",
            data={"mission_id": mission.id},
        )
        sent += 1
    return sent


def no_show_count(provider_user):
    return Mission.objects.filter(provider=provider_user, client_says_came=False, arrived_at__isnull=True).count()


def record_answer(mission, came):
    """Réponse du client. Renvoie la mission à jour, ou None si la question n'est pas ouverte."""
    now = timezone.now()
    with transaction.atomic():
        mission = Mission.objects.select_for_update().select_related("request", "quote").get(pk=mission.pk)
        if not question_open(mission, now):
            return None
        mission.client_says_came = came
        mission.client_answered_at = now
        fields = ["client_says_came", "client_answered_at", "updated_at"]
        if not came:
            # le client est libre de republier ; l'artisan ne récupère pas ses points
            mission.status = Mission.Status.CANCELLED
            fields.append("status")
            mission.request.status = ServiceRequest.Status.CANCELLED
            mission.request.save(update_fields=["status", "updated_at"])
            mission.quote.status = Quote.Status.REJECTED
            mission.quote.save(update_fields=["status", "updated_at"])
        mission.save(update_fields=fields)
    if not came:
        _handle_no_show(mission)
    return mission


def _handle_no_show(mission):
    provider = mission.provider
    count = no_show_count(provider)
    notify(
        provider, "no_show_reported", "Absence signalée par le client",
        f"Le client indique que vous n'êtes pas venu pour « {mission.request.title} ». "
        f"Absences signalées : {count}/{settings.NO_SHOW_SUSPEND_AT}.",
        data={"mission_id": mission.id},
    )
    suspended = False
    if count >= settings.NO_SHOW_SUSPEND_AT:
        suspended = bool(
            ProviderProfile.objects.filter(
                user=provider, verification_status=ProviderProfile.Verification.APPROVED
            ).update(verification_status=ProviderProfile.Verification.PENDING)
        )
        if suspended:
            profile = ProviderProfile.objects.get(user=provider)
            note = f"[{timezone.localtime():%d/%m/%Y}] Suspendu automatiquement : {count} absences signalées par des clients."
            profile.verification_notes = f"{profile.verification_notes}\n{note}".strip()
            profile.save(update_fields=["verification_notes"])
            notify(
                provider, "account_suspended", "Compte suspendu",
                "Plusieurs clients signalent que vous n'êtes pas venu. Vous ne recevez plus de demandes "
                "jusqu'à la vérification de votre compte par BRICOOL.",
            )
    _email_admin(mission, count, suspended)


def _email_admin(mission, count, suspended):
    to = settings.PAYMENTS_NOTIFY_EMAIL
    if not to:
        return
    provider = mission.provider
    lines = [
        "Un client signale que l'artisan n'est pas venu (aucune arrivée confirmée par GPS).",
        "",
        f"Artisan : {provider.full_name or '—'} ({provider.phone})",
        f"Mission : #{mission.id} « {mission.request.title} »",
        f"Absences signalées pour cet artisan : {count}",
        "Compte SUSPENDU automatiquement (remis en attente)." if suspended else "",
        "",
        "Admin : /admin/marketplace/mission/?client_says_came__exact=0",
    ]
    try:
        send_mail(f"Absence d'artisan signalée — {provider.phone}", "\n".join(lines), None, [to])
    except Exception:  # l'email ne doit jamais bloquer la réponse du client
        logger.exception("Email d'absence non envoyé (mission %s)", mission.pk)
