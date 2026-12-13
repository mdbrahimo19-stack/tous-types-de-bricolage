"""Les 69 wilayas et 1 541 communes d'Algérie : noms, code postal et centre GPS (data/*.csv).

Sources et licences : data/SOURCES.md.

- Wilaya absente : créée et ouverte au service. Wilaya existante : jamais rouverte ni renommée
  (on peut en fermer une dans l'admin, elle le reste).
- Commune existante : retrouvée par son code ONS, sinon par son nom dans sa wilaya actuelle ou
  ancienne, puis complétée et rattachée à sa wilaya actuelle. Son nom et son numéro ne changent pas.

Idempotent :
    python manage.py load_commune_geo
"""
import csv
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.locations.models import Commune, Wilaya

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
SIX = Decimal("0.000001")

# Villages ou doublons de nos anciennes listes, qui ne sont pas des communes officielles.
NOT_COMMUNES = [
    ("05", "Amentane"), ("05", "Nara"), ("06", "Letnayen"), ("06", "Mouzaïa"), ("13", "Akid Abbes"),
    ("15", "Aït Aïcha"), ("19", "Bouferoudj"), ("19", "Oued Sebt"), ("19", "Ouled Ayad"),
    ("19", "Oum Ladjoul"), ("31", "Hassiane Ettoual"),
]


def read_csv(name):
    with open(DATA_DIR / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Command(BaseCommand):
    help = "Charge toutes les wilayas et communes d'Algérie (noms, codes postaux, positions GPS)."

    @transaction.atomic
    def handle(self, *args, **options):
        wilayas = {w.code.zfill(2): w for w in Wilaya.objects.all()}
        new_wilayas = 0
        for row in read_csv("wilayas.csv"):
            if row["code"] not in wilayas:
                wilayas[row["code"]] = Wilaya.objects.create(
                    code=row["code"], name_fr=row["name_fr"], name_ar=row["name_ar"], is_active=True,
                )
                new_wilayas += 1

        removed, kept = self._remove_false_communes()

        existing = list(Commune.objects.select_related("wilaya"))
        by_code = {c.code_ons: c for c in existing if c.code_ons}
        by_name = {(c.wilaya.code.zfill(2), c.name_fr): c for c in existing if not c.code_ons}
        updated = created = 0
        for row in read_csv("communes_geo.csv"):
            code, name = int(row["code_ons"]), row["commune"]
            commune = (
                by_code.get(code) or by_name.get((row["wilaya"], name)) or by_name.get((row["wilaya_48"], name))
            )
            if commune is None:
                commune = Commune(name_fr=name)
                created += 1
            else:
                updated += 1
            commune.code_ons = code
            commune.wilaya = wilayas[row["wilaya"]]
            commune.name_ar = commune.name_ar or row["name_ar"]
            commune.postal_code = row["postal_code"] or commune.postal_code
            commune.latitude = Decimal(row["lat"]).quantize(SIX)
            commune.longitude = Decimal(row["lng"]).quantize(SIX)
            commune.save()

        for commune in Commune.objects.filter(search_key=""):  # ajoutées à la main dans l'admin
            commune.save(update_fields=["search_key"])

        self.stdout.write(self.style.SUCCESS(
            f"OK · wilayas : {len(wilayas)} (+{new_wilayas}) · communes : {Commune.objects.count()} "
            f"(+{created}, complétées : {updated}, retirées : {removed})"
        ))
        if kept:
            self.stdout.write(self.style.WARNING(
                "Pas des communes officielles, mais utilisées par des comptes ou demandes : " + ", ".join(kept)
            ))

    @staticmethod
    def _remove_false_communes():
        """Retire les faux noms, sauf s'ils servent déjà à un compte, une adresse ou une demande."""
        removed, kept = 0, []
        for code, name in NOT_COMMUNES:
            commune = Commune.objects.filter(wilaya__code=code, name_fr=name, code_ons=None).first()
            if commune is None:
                continue
            used = any(
                rel.related_model._default_manager.filter(**{rel.field.name: commune}).exists()
                for rel in Commune._meta.get_fields(include_hidden=True)
                if rel.auto_created and not rel.concrete
            )
            if used:
                kept.append(f"{name} ({code})")
            else:
                commune.delete()
                removed += 1
        return removed, kept
