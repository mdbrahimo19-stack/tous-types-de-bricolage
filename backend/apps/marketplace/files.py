"""Photos des messages : dossier privé, lues par un lien signé.

Seuls les deux participants reçoivent ce lien (l'API des messages est réservée à la conversation).
Il change chaque jour et cesse de marcher après un à deux jours : un lien copié ailleurs ne reste pas ouvert.
"""
from django.core import signing
from django.http import FileResponse, Http404
from django.urls import reverse
from django.utils import timezone

from .models import Message

_signer = signing.Signer(salt="bricool.message-photo")


def message_photo_path(message):
    # le jour (et non la seconde) : le lien reste le même dans la journée, l'app ne recharge pas la photo
    token = _signer.sign_object([message.pk, timezone.now().date().toordinal()])
    return reverse("marketplace:message-photo", args=[token])


def message_photo(request, token):
    try:
        pk, day = _signer.unsign_object(token)
    except (signing.BadSignature, ValueError):
        raise Http404 from None
    if timezone.now().date().toordinal() - day not in (0, 1):
        raise Http404
    msg = Message.objects.filter(pk=pk).first()
    if msg is None or not msg.attachment or not msg.attachment.storage.exists(msg.attachment.name):
        raise Http404
    resp = FileResponse(msg.attachment.open("rb"), content_type="image/jpeg")
    resp["Cache-Control"] = "private, max-age=86400"
    resp["X-Content-Type-Options"] = "nosniff"
    return resp
