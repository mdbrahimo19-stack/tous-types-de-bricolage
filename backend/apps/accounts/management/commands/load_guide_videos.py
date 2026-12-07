"""Charge les vidéos « Comment ça marche ? » dans l'app (modèle GuideVideo).

    python manage.py load_guide_videos <dossier>

Le dossier contient les MP4 fabriqués par marketing/videos (render.mjs) :
    BRICOOL-client.mp4, BRICOOL-professionnel.mp4, BRICOOL-client-arabe.mp4, BRICOOL-professionnel-arabe.mp4
La version « -voix-humaine » d'une vidéo est prise en priorité si elle existe.
Une vidéo déjà présente pour le même espace et la même langue est remplacée. Les fichiers source ne sont pas modifiés.
"""
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import GuideVideo

VIDEOS = [
    # (nom du fichier sans .mp4, espace, langue, titre)
    ("BRICOOL-client", "client", "fr", "Comment ça marche ? (client)"),
    ("BRICOOL-professionnel", "pro", "fr", "Comment ça marche ? (professionnel)"),
    ("BRICOOL-client-arabe", "client", "ar", "كيف يعمل التطبيق؟ (الزبون)"),
    ("BRICOOL-professionnel-arabe", "pro", "ar", "كيف يعمل التطبيق؟ (المهني)"),
]


def mp4_seconds(path):
    """Durée d'un MP4 lue dans l'en-tête « mvhd » (sans outil externe) ; None si illisible."""
    data = Path(path).read_bytes()
    i = data.find(b"mvhd")
    if i < 0:
        return None
    version = data[i + 4]
    if version == 1:
        scale = int.from_bytes(data[i + 24:i + 28], "big")
        duration = int.from_bytes(data[i + 28:i + 36], "big")
    else:
        scale = int.from_bytes(data[i + 16:i + 20], "big")
        duration = int.from_bytes(data[i + 20:i + 24], "big")
    return round(duration / scale) if scale else None


class Command(BaseCommand):
    help = "Charge les vidéos explicatives (client / professionnel, français / arabe) depuis un dossier."

    def add_arguments(self, parser):
        parser.add_argument("folder", help="Dossier contenant les fichiers BRICOOL-*.mp4")

    def handle(self, folder, **options):
        folder = Path(folder)
        if not folder.is_dir():
            raise CommandError(f"Dossier introuvable : {folder}")
        loaded = 0
        for stem, audience, language, title in VIDEOS:
            src = next((p for p in (folder / f"{stem}-voix-humaine.mp4", folder / f"{stem}.mp4") if p.exists()), None)
            if src is None:
                self.stdout.write(f"  — {stem}.mp4 absent : ignoré")
                continue
            video = GuideVideo.objects.filter(audience=audience, language=language).first() or GuideVideo(
                audience=audience, language=language
            )
            old = video.file.name if video.pk and video.file else None
            video.title = title
            video.duration_seconds = mp4_seconds(src)
            video.is_active = True
            with src.open("rb") as fh:
                video.file.save(f"{audience}-{language}.mp4", File(fh), save=False)
            video.save()
            if old and old != video.file.name:
                video.file.storage.delete(old)  # l'ancienne version de cette vidéo, devenue inutile
            loaded += 1
            self.stdout.write(f"  ✓ {video} ← {src.name} ({video.duration_seconds or '?'} s)")
        self.stdout.write(self.style.SUCCESS(f"{loaded} vidéo(s) chargée(s)."))
