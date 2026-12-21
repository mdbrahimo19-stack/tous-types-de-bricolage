"""Essai sans téléphone passerelle : fait comme si BRICOOL avait reçu ce SMS.

    python manage.py simulate_inbound_sms 0555123456 "BRICOOL 482915"
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts import inbound


class Command(BaseCommand):
    help = "Simule un SMS reçu (développement seulement)."

    def add_arguments(self, parser):
        parser.add_argument("phone")
        parser.add_argument("message")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Interdit en production (DJANGO_DEBUG=False).")
        ok = inbound.receive(options["phone"], options["message"])
        self.stdout.write("Numéro validé." if ok else "Aucune vérification en attente pour ce numéro et ce code.")
