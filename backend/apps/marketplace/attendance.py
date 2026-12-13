"""Témoignage du client après le rendez-vous : travail effectué, non effectué, ou artisan pas venu.

« Effectué » termine la mission. Sans réponse WORK_AUTO_CONFIRM_HOURS après la question, le
travail est considéré comme effectué. « Non effectué » annule la mission et prévient l'administrateur.

« Pas venu » (seulement sans arrivée confirmée par GPS) annule la mission et compte en plus
une absence. À NO_SHOW_SUSPEND_AT absences, l'artisan est remis « en attente » de vérification :
il ne reçoit plus de demandes jusqu'à la décision de l'administrateur.
"""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import ProviderProfile

from . import fraud
from .models import Mission, Quote, ServiceRequest, SuspiciousEvent
from .notifications import notify
from .reputation import recompute_provider_reputation

WAITING = (Mission.Status.PLANNED, Mission.Status.CONFIRMED)
WORK_STATUSES = (*WAITING, Mission.Status.IN_PROGRESS, Mission.Status.COMPLETED)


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


def work_open(mission, now=None):
    """Le client peut-il répondre « travail effectué / non effectué » ?"""
    now = now or timezone.now()
    return (
        mission.status in WORK_STATUSES
        and mission.client_says_done is None
        and mission.work_auto_confirmed_at is None
        and mission.paid_at is None  # payé = travail fait
        and (
            mission.arrived_at is not None
            or mission.status == Mission.Status.COMPLETED
            or (mission.scheduled_at is not None and now >= mission.scheduled_at)
        )
    )


def work_deadline(mission):
    """Sans réponse du client à cette date, le travail est considéré effectué (None : pas encore demandé)."""
    if mission.attendance_asked_at is None or not work_open(mission):
        return None
    return mission.attendance_asked_at + timedelta(hours=settings.WORK_AUTO_CONFIRM_HOURS)


def _unanswered():
    return Mission.objects.filter(
        status__in=WORK_STATUSES, client_says_done__isnull=True,
        work_auto_confirmed_at__isnull=True, paid_at__isnull=True,
    )


def ask_due():
    """Envoie « Travail effectué ? » aux clients : rendez-vous passé sans arrivée confirmée,
    artisan sur place depuis longtemps sans clôture, ou mission terminée sans question envoyée."""
    now = timezone.now()
    due = _unanswered().filter(attendance_asked_at__isnull=True).filter(
        Q(status__in=WAITING, arrived_at__isnull=True,
          scheduled_at__lte=now - timedelta(minutes=settings.ATTENDANCE_ASK_AFTER_MINUTES))
        | Q(status=Mission.Status.IN_PROGRESS,
            arrived_at__lte=now - timedelta(hours=settings.WORK_ASK_AFTER_HOURS))
        | Q(status=Mission.Status.COMPLETED)
    ).select_related("request__client")
    sent = 0
    for mission in due:
        # marque d'abord : jamais deux fois la même question, même si deux planificateurs tournent
        if not Mission.objects.filter(pk=mission.pk, attendance_asked_at__isnull=True).update(
            attendance_asked_at=timezone.now()
        ):
            continue
        notify(
            mission.request.client, "attendance_question", "Le travail est-il effectué ?",
            f"« {mission.request.title[:60]} » : répondez par effectué ou non effectué. Sans réponse sous "
            f"{settings.WORK_AUTO_CONFIRM_HOURS} h, il sera considéré comme effectué.",
            data={"mission_id": mission.id},
        )
        sent += 1
    return sent


def auto_confirm_due():
    """Client sans réponse après le délai : le travail est considéré comme effectué."""
    limit = timezone.now() - timedelta(hours=settings.WORK_AUTO_CONFIRM_HOURS)
    confirmed = 0
    for pk in list(_unanswered().filter(attendance_asked_at__lte=limit).values_list("pk", flat=True)):
        with transaction.atomic():
            mission = Mission.objects.select_for_update().select_related("request").get(pk=pk)
            # relu sous verrou : le client a pu répondre, ou le rendez-vous être déplacé, entre-temps
            if not work_open(mission) or mission.attendance_asked_at is None or mission.attendance_asked_at > limit:
                continue
            mission.work_auto_confirmed_at = timezone.now()
            _finish(mission, ["work_auto_confirmed_at"])
        recompute_provider_reputation(mission.provider)
        title = mission.request.title[:60]
        notify(
            mission.request.client, "work_auto_confirmed", "Travail considéré comme effectué",
            f"Vous n'avez pas répondu pour « {title} ». Vous pouvez laisser un avis ; "
            "en cas de problème, contactez BRICOOL.",
            data={"mission_id": mission.id},
        )
        notify(
            mission.provider, "work_auto_confirmed", "Travail considéré comme effectué",
            f"Le client n'a pas répondu pour « {title} » : la mission est terminée.",
            data={"mission_id": mission.id},
        )
        confirmed += 1
    return confirmed


def _finish(mission, fields):
    """Termine la mission si l'artisan ne l'avait pas déjà clôturée, et enregistre `fields`."""
    if mission.status != Mission.Status.COMPLETED:
        mission.status = Mission.Status.COMPLETED
        mission.ended_at = timezone.now()
        fields = [*fields, "status", "ended_at"]
        mission.request.status = ServiceRequest.Status.COMPLETED
        mission.request.save(update_fields=["status", "updated_at"])
    mission.save(update_fields=[*fields, "updated_at"])


def _cancel(mission, fields):
    """Le client est libre de republier ; l'artisan ne récupère pas ses points."""
    mission.status = Mission.Status.CANCELLED
    mission.save(update_fields=[*fields, "status", "updated_at"])
    mission.request.status = ServiceRequest.Status.CANCELLED
    mission.request.save(update_fields=["status", "updated_at"])
    mission.quote.status = Quote.Status.REJECTED
    mission.quote.save(update_fields=["status", "updated_at"])


def record_work(mission, done):
    """Réponse à « Travail effectué ? ». Renvoie la mission, ou None si la question n'est pas ouverte."""
    with transaction.atomic():
        mission = Mission.objects.select_for_update().select_related("request", "quote").get(pk=mission.pk)
        if not work_open(mission):
            return None
        mission.client_says_done = done
        mission.client_says_came = True  # « pas venu » a sa propre réponse (record_answer)
        mission.client_answered_at = timezone.now()
        fields = ["client_says_done", "client_says_came", "client_answered_at"]
        if done:
            _finish(mission, fields)
        else:
            _cancel(mission, fields)
    recompute_provider_reputation(mission.provider)
    title = mission.request.title[:60]
    if done:
        notify(mission.provider, "work_confirmed", "Travail confirmé par le client",
               f"Le client confirme que « {title} » est effectué.", data={"mission_id": mission.id})
        return mission
    notify(mission.provider, "work_not_done", "Travail non effectué selon le client",
           f"Le client indique que « {title} » n'est pas effectué. BRICOOL va vérifier ; "
           "si c'est faux, contactez-nous.", data={"mission_id": mission.id})
    count = Mission.objects.filter(provider=mission.provider, client_says_done=False).count()
    arrival = "Arrivée confirmée par GPS." if mission.arrived_at else "Aucune arrivée confirmée par GPS."
    fraud.flag(SuspiciousEvent.Kind.WORK_NOT_DONE, provider=mission.provider, client=mission.request.client,
               mission=mission, details=f"Le client indique que le travail n'est pas effectué. {arrival} "
                                        f"Signalements de ce type pour cet artisan : {count}.")
    return mission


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
        fields = ["client_says_came", "client_answered_at"]
        if came:
            mission.save(update_fields=[*fields, "updated_at"])
        else:
            _cancel(mission, fields)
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
    details = (
        "Le client signale que l'artisan n'est pas venu (aucune arrivée confirmée par GPS). "
        f"Absences signalées pour cet artisan : {count}."
    )
    if suspended:
        details += " Compte SUSPENDU automatiquement (remis en attente de vérification)."
    fraud.flag(SuspiciousEvent.Kind.NO_SHOW, provider=provider, client=mission.request.client,
               mission=mission, details=details)
