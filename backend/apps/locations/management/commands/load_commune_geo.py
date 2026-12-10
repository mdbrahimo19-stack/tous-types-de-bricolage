"""Code postal, centre GPS et nom arabe des communes, depuis data/communes_geo.csv.

Sources : Wikidata (CC0) pour les positions, noms arabes et la plupart des codes postaux ;
GeoNames (CC BY 4.0, https://www.geonames.org) pour quelques codes postaux manquants.

Colonnes : wilaya, commune, name_ar, postal_code, lat, lng, statut
  statut « ok »       : commune existante, complétée (le nom arabe n'est écrit que s'il est vide)
  statut « nouvelle » : commune absente de la liste de départ (Alger), créée si sa wilaya existe

Idempotent :
    python manage.py load_commune_geo
"""
import csv
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.locations.models import Commune, Wilaya

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "communes_geo.csv"
SIX = Decimal("0.000001")


class Command(BaseCommand):
    help = "Ajoute code postal, coordonnées GPS et nom arabe aux communes (et les communes d'Alger manquantes)."

    @transaction.atomic
    def handle(self, *args, **options):
        wilayas = {w.code.zfill(2): w for w in Wilaya.objects.all()}
        index = {
            (c.wilaya.code.zfill(2), c.name_fr): c
            for c in Commune.objects.select_related("wilaya")
        }
        updated = created = skipped = 0
        with open(DATA_FILE, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                key = (row["wilaya"].zfill(2), row["commune"])
                commune = index.get(key)
                if commune is None:
                    wilaya = wilayas.get(key[0])
                    if row["statut"] != "nouvelle" or wilaya is None:
                        skipped += 1
                        continue
                    commune = Commune(wilaya=wilaya, name_fr=row["commune"])
                    created += 1
                else:
                    updated += 1
                if row["name_ar"] and not commune.name_ar:
                    commune.name_ar = row["name_ar"]
                if row["postal_code"]:
                    commune.postal_code = row["postal_code"]
                commune.latitude = Decimal(row["lat"]).quantize(SIX)
                commune.longitude = Decimal(row["lng"]).quantize(SIX)
                commune.save()
                index[key] = commune
        without = Commune.objects.filter(latitude__isnull=True).count()
        self.stdout.write(self.style.SUCCESS(
            f"OK · communes complétées : {updated} · ajoutées : {created} · sans coordonnées : {without}"
            + (f" · lignes ignorées : {skipped}" if skipped else "")
        ))
