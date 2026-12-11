"""Demande aux clients « L'artisan est-il venu ? » quand l'arrivée n'a pas été confirmée par GPS.

À lancer toutes les 5 minutes (service `scheduler` de deploy/docker-compose.yml) :
    python manage.py ask_attendance
"""
from django.core.management.base import BaseCommand

from apps.marketplace.attendance import ask_due


class Command(BaseCommand):
    help = "Envoie la question « L'artisan est-il venu ? » après les rendez-vous sans arrivée confirmée."

    def handle(self, *args, **options):
        sent = ask_due()
        self.stdout.write(self.style.SUCCESS(f"{sent} question(s) envoyée(s) aux clients."))
