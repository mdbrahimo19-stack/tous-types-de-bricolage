"""Données de départ : catégories de services, puis toutes les wilayas et communes d'Algérie.

Idempotent : peut être relancé sans créer de doublons.
    python manage.py seed_base
"""
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Category

CATEGORIES = [
    # (name_fr, name_ar, icon, unit, price_min, price_max)
    ("Plomberie", "سباكة", "pipe", "forfait", 1500, 8000),
    ("Électricité", "كهرباء", "bolt", "forfait", 1500, 10000),
    ("Climatisation", "تكييف", "air-conditioning", "forfait", 2000, 15000),
    ("Peinture", "دهن", "paint-roller", "m2", 200, 600),
    ("Maçonnerie", "بناء", "wall", "jour", 4000, 9000),
    ("Menuiserie", "نجارة", "hammer", "forfait", 3000, 20000),
    ("Réparation électroménager", "تصليح أجهزة كهرومنزلية", "washing-machine", "forfait", 1000, 7000),
    ("Nettoyage", "تنظيف", "spray", "forfait", 2000, 12000),
    ("Jardinage", "بستنة", "plant", "forfait", 2000, 10000),
    ("Déménagement", "نقل الأثاث", "truck", "forfait", 5000, 30000),
    ("Mécanicien auto", "ميكانيكي سيارات", "car-wrench", "forfait", 2000, 15000),
    ("Électricien auto", "كهربائي سيارات", "car-battery", "forfait", 1500, 10000),
    ("Maintenance informatique", "صيانة معلوماتية", "computer", "forfait", 1000, 8000),
    ("Réparateur TV", "تصليح تلفزيون", "tv", "forfait", 1500, 6000),
    # --- catalogue élargi (prix indicatifs à compléter dans l'admin) ---------------
    # bâtiment et second œuvre
    ("Carrelage", "تبليط", "tiles", "m2", None, None),
    ("Plâtrerie et faux plafond", "جبس وأسقف مستعارة", "ceiling", "m2", None, None),
    ("Étanchéité", "عزل مائي", "roof", "m2", None, None),
    ("Pose de parquet", "تركيب الباركي", "floor", "m2", None, None),
    ("Vitrerie", "زجاج", "window", "forfait", None, None),
    ("Serrurerie", "أقفال", "key", "forfait", None, None),
    ("Ferronnerie et soudure", "حدادة ولحام", "welding", "forfait", None, None),
    ("Aluminium et PVC", "ألمنيوم وبي في سي", "door", "forfait", None, None),
    ("Chauffage et chaudière", "تدفئة وسخانات", "heater", "forfait", None, None),
    ("Débouchage de canalisations", "تسليك المجاري", "drain", "forfait", None, None),
    ("Lavage de citernes", "تنظيف الخزانات", "water-tank", "forfait", None, None),
    ("Décoration intérieure", "ديكور داخلي", "sofa", "forfait", None, None),
    ("Montage de meubles", "تركيب الأثاث", "cabinet", "forfait", None, None),
    ("Tapisserie et rideaux", "تنجيد وستائر", "curtains", "forfait", None, None),
    ("Entretien de piscine", "صيانة المسابح", "pool", "forfait", None, None),
    # sécurité, électronique
    ("Caméras de surveillance", "كاميرات المراقبة", "cctv", "forfait", None, None),
    ("Antenne et parabole", "هوائيات وصحون مقعرة", "satellite", "forfait", None, None),
    ("Réparation de téléphones", "تصليح الهواتف", "phone", "forfait", None, None),
    # nettoyage, hygiène
    ("Désinsectisation et dératisation", "مكافحة الحشرات والقوارض", "bug", "forfait", None, None),
    ("Nettoyage de canapés et tapis", "تنظيف الأرائك والزرابي", "carpet", "forfait", None, None),
    # services à la personne
    ("Garde d'enfants", "رعاية الأطفال", "baby", "heure", None, None),
    ("Aide à domicile", "مساعدة منزلية", "home-heart", "heure", None, None),
    ("Cours particuliers", "دروس خصوصية", "school", "heure", None, None),
    ("Coiffure à domicile", "حلاقة وتجميل في المنزل", "scissors", "forfait", None, None),
    # événements
    ("Cuisinier et traiteur", "طباخ وممون حفلات", "chef", "forfait", None, None),
    ("Cuisinière à domicile", "طباخة في المنزل", "chef", "forfait", None, None),
    ("Pâtissière (gâteaux et gâteaux traditionnels)", "صانعة الحلويات", "cake", "forfait", None, None),
    ("Pâtisserie traditionnelle (makrout, baklawa, griwech…)", "الحلويات التقليدية (مقروط، بقلاوة، قريوش…)", "cake", "forfait", None, None),
    ("Couturière", "خياطة", "sewing", "forfait", None, None),
    ("Photographe", "مصور", "camera", "forfait", None, None),
    ("DJ pour fêtes et mariages", "دي جي للأعراس والحفلات", "music", "forfait", None, None),
    ("Location de tables et chaises pour fêtes", "كراء الطاولات والكراسي للحفلات", "chair", "forfait", None, None),
    ("Location de tenues de fête (robes, caftans, costumes)", "كراء ألبسة الأعراس والحفلات", "dress", "forfait", None, None),
    # transport, automobile
    ("Transport de marchandises", "نقل البضائع", "van", "forfait", None, None),
    ("Carrosserie auto", "هيكلة السيارات", "car-door", "forfait", None, None),
    ("Lavage auto à domicile", "غسل السيارات في المنزل", "car-wash", "forfait", None, None),
    ("Dépannage et remorquage", "سحب وإسعاف السيارات", "tow-truck", "forfait", None, None),
]


class Command(BaseCommand):
    help = "Crée ou met à jour les catégories et les wilayas avec leurs communes."

    @transaction.atomic
    def handle(self, *args, **options):
        created_cats = 0
        for order, (fr, ar, icon, unit, pmin, pmax) in enumerate(CATEGORIES, start=1):
            _, created = Category.objects.update_or_create(
                slug=self._slug(fr),
                defaults={
                    "name_fr": fr, "name_ar": ar, "icon": icon, "unit": unit,
                    "price_min": pmin, "price_max": pmax, "order": order, "is_active": True,
                    "parent": None,
                },
            )
            created_cats += int(created)

        self.stdout.write(self.style.SUCCESS(
            f"OK · catégories: +{created_cats} (total {Category.objects.count()})"
        ))
        # les 69 wilayas et 1 541 communes, avec code postal et centre GPS
        call_command("load_commune_geo", stdout=self.stdout)

    @staticmethod
    def _slug(name):
        from django.utils.text import slugify
        return slugify(name)
