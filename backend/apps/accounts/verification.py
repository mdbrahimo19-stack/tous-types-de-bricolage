"""Vérification des artisans : pièces envoyées (identité, diplômes) et décision de l'équipe.

Les images sont gardées dans PRIVATE_MEDIA_ROOT, jamais servies par /media/ : seul un administrateur
connecté peut les ouvrir (voir ProviderDocumentAdmin.open_file). Elles sont effacées
DOCUMENT_RETENTION_DAYS jours après la décision ; il ne reste que le type, le résultat et la date.
"""
import io
import logging
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.utils import timezone
from PIL import Image, ImageOps

from .models import ProviderDocument, ProviderProfile

logger = logging.getLogger("ttb.verification")

MAX_SIDE = 2000  # assez pour lire une carte d'identité, sans garder un fichier énorme


def clean_image(upload):
    """Réécrit l'image en JPEG : retire les informations cachées (position GPS, modèle du téléphone)."""
    upload.seek(0)
    with Image.open(upload) as img:
        img = ImageOps.exif_transpose(img).convert("RGB")
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=85)
    return ContentFile(out.getvalue(), name="piece.jpg")


def notify_team(subject, lines):
    """E-mail à l'équipe ; ne bloque jamais l'action de l'utilisateur."""
    to = settings.PAYMENTS_NOTIFY_EMAIL
    if not to:
        return
    try:
        send_mail(f"BRICOOL — {subject}", "\n".join(lines), None, [to])
    except Exception:
        logger.exception("E-mail à l'équipe non envoyé (%s)", subject)


def add_document(profile, kind, upload):
    """Enregistre une pièce ; une nouvelle pièce du même type remplace l'ancienne (sauf les diplômes)."""
    already_waiting = profile.documents.filter(status=ProviderDocument.Status.PENDING).exists()
    old = [] if kind == ProviderDocument.Kind.DIPLOMA else list(profile.documents.filter(kind=kind))
    doc = ProviderDocument.objects.create(provider=profile, kind=kind, file=clean_image(upload))
    for previous in old:
        delete_document(previous)
    if not already_waiting:  # un seul e-mail par envoi groupé
        user = profile.user
        notify_team(
            f"Pièces à vérifier — {user.phone}",
            [
                f"{user.full_name or 'Un artisan'} ({user.phone}) a envoyé des pièces à vérifier.",
                "",
                f"Admin : /admin/accounts/providerprofile/{profile.pk}/change/",
            ],
        )
    return doc


def delete_document(doc):
    if doc.file:
        doc.file.delete(save=False)
    doc.delete()


def document_reviewed(doc):
    """Après la décision de l'équipe sur une pièce : date, et message à l'artisan si elle est refusée."""
    from apps.marketplace.notifications import notify

    doc.reviewed_at = None if doc.status == ProviderDocument.Status.PENDING else timezone.now()
    doc.save(update_fields=["reviewed_at"])
    if doc.status == ProviderDocument.Status.REJECTED:
        reason = doc.reject_reason or "photo illisible ou incomplète"
        notify(
            doc.provider.user, "document_rejected", "Pièce à renvoyer",
            f"{doc.get_kind_display()} : {reason}"[:255],
        )


def profile_reviewed(profile):
    """Prévient l'artisan que son compte est validé ou refusé."""
    from apps.marketplace.notifications import notify

    if profile.verification_status == ProviderProfile.Verification.APPROVED:
        profile.verified_at = timezone.now()
        profile.save(update_fields=["verified_at"])
        notify(profile.user, "account_approved", "Votre compte est validé",
               "Vous recevez maintenant les demandes proches de vous.")
    elif profile.verification_status == ProviderProfile.Verification.REJECTED:
        notify(profile.user, "account_rejected", "Votre compte n'est pas validé",
               "Vérifiez votre profil et vos pièces, ou contactez-nous.")


def set_profile_status(profile, status):
    """Change le statut d'un artisan et le prévient. Sans effet si le statut est déjà le même."""
    if profile.verification_status == status:
        return False
    profile.verification_status = status
    profile.save(update_fields=["verification_status"])
    profile_reviewed(profile)
    return True


def purge_documents(now=None):
    """Efface les images dont la décision date de plus de DOCUMENT_RETENTION_DAYS jours."""
    limit = (now or timezone.now()) - timedelta(days=settings.DOCUMENT_RETENTION_DAYS)
    n = 0
    for doc in ProviderDocument.objects.filter(reviewed_at__lt=limit).exclude(file=""):
        doc.file.delete(save=False)
        doc.file = ""
        doc.save(update_fields=["file"])
        n += 1
    return n
