"""Demande aux clients « Travail effectué ? », puis le considère comme effectué s'ils ne répondent pas.

À lancer toutes les 5 minutes (service `scheduler` de deploy/docker-compose.yml) :
    python manage.py ask_attendance
"""
from django.core.management.base import BaseCommand

from apps.marketplace.attendance import ask_due, auto_confirm_due


class Command(BaseCommand):
    help = "Envoie « Travail effectué ? » aux clients et valide les travaux restés sans réponse."

    def handle(self, *args, **options):
        sent = ask_due()
        confirmed = auto_confirm_due()
        self.stdout.write(self.style.SUCCESS(
            f"{sent} question(s) envoyée(s) aux clients, {confirmed} travail(aux) considéré(s) effectué(s)."
        ))
