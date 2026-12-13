"""Commune à l'inscription : recherche (nom, code postal), commune la plus proche du GPS, rangement."""
from decimal import Decimal
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import ClientProfile, ProviderProfile, User

from .models import Commune, Wilaya

PHONE = "+213661234500"


@override_settings(
    SMS_BACKEND="console", OTP_EXPOSE_IN_RESPONSE=True,
    REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}},
)
class CommuneGeoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        alger = Wilaya.objects.create(code="16", name_fr="Alger", name_ar="الجزائر", is_active=True)
        cls.ouled_fayet = Commune.objects.create(
            wilaya=alger, name_fr="Ouled Fayet", name_ar="أولاد فايت", postal_code="16094",
            latitude=Decimal("36.733300"), longitude=Decimal("2.950000"),
        )
        cls.kouba = Commune.objects.create(
            wilaya=alger, name_fr="Kouba", postal_code="16006",
            latitude=Decimal("36.734400"), longitude=Decimal("3.084800"),
        )
        closed = Wilaya.objects.create(code="31", name_fr="Oran", is_active=False)
        Commune.objects.create(wilaya=closed, name_fr="Oran", postal_code="31000",
                               latitude=Decimal("35.69"), longitude=Decimal("-0.63"))

    def setUp(self):
        cache.clear()
        self.api = APIClient()

    def test_search_by_name_arabic_name_and_postal_code(self):
        by_name = self.api.get("/api/communes/", {"search": "fayet"}).data
        self.assertEqual([c["name_fr"] for c in by_name["results"]], ["Ouled Fayet"])
        self.assertEqual(by_name["results"][0]["postal_code"], "16094")
        self.assertEqual(by_name["results"][0]["wilaya_name_fr"], "Alger")
        by_ar = self.api.get("/api/communes/", {"search": "فايت"}).data
        self.assertEqual(by_ar["count"], 1)
        by_code = self.api.get("/api/communes/", {"search": "1600"}).data
        self.assertEqual([c["name_fr"] for c in by_code["results"]], ["Kouba"])
        # wilaya pas encore ouverte : pas proposée
        self.assertEqual(self.api.get("/api/communes/", {"search": "310"}).data["count"], 0)

    def test_nearest_commune_from_gps(self):
        resp = self.api.get("/api/communes/nearest/", {"lat": "36.74", "lng": "2.96"})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.data["name_fr"], "Ouled Fayet")
        self.assertLess(resp.data["distance_km"], 5)

    def test_nearest_far_away_or_invalid(self):
        far = self.api.get("/api/communes/nearest/", {"lat": "22.78", "lng": "5.52"})  # Tamanrasset
        self.assertEqual(far.status_code, 404)
        self.assertEqual(far.data["code"], "too_far")
        self.assertEqual(self.api.get("/api/communes/nearest/", {"lat": "abc"}).status_code, 400)
        self.assertEqual(self.api.get("/api/communes/nearest/", {"lat": "99", "lng": "0"}).status_code, 400)

    def _register(self, **extra):
        code = self.api.post("/api/auth/otp/request/", {"phone": PHONE, "purpose": "registration"},
                             format="json").data["debug_code"]
        body = {"phone": PHONE, "code": code, "purpose": "registration", "full_name": "Amine",
                "accept_privacy": True, **extra}
        return self.api.post("/api/auth/otp/verify/", body, format="json")

    def test_client_registration_keeps_commune_but_not_gps(self):
        resp = self._register(commune=self.ouled_fayet.id, latitude=36.74, longitude=2.96)
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.data["user"]["client_profile"]["commune_name"], "Ouled Fayet")
        user = User.objects.get(phone=PHONE)
        self.assertEqual(ClientProfile.objects.get(user=user).commune, self.ouled_fayet)
        self.assertFalse(ProviderProfile.objects.filter(user=user).exists())

    def test_pro_registration_sets_base_zone_and_position(self):
        resp = self._register(commune=self.kouba.id, as_provider=True, latitude=36.7351, longitude=3.0861)
        self.assertEqual(resp.status_code, 200, resp.content)
        pro = ProviderProfile.objects.get(user__phone=PHONE)
        self.assertEqual(pro.base_wilaya_id, self.kouba.wilaya_id)
        self.assertEqual(list(pro.service_communes.all()), [self.kouba])
        self.assertEqual(pro.latitude, Decimal("36.735100"))

    def test_pro_without_gps_gets_commune_centre(self):
        self._register(commune=self.kouba.id, as_provider=True)
        pro = ProviderProfile.objects.get(user__phone=PHONE)
        self.assertEqual(pro.latitude, self.kouba.latitude)

    def test_commune_of_closed_wilaya_is_refused(self):
        oran = Commune.objects.get(name_fr="Oran")
        self.assertEqual(self._register(commune=oran.id).status_code, 400)

    def test_search_ignores_accents_and_puts_best_match_first(self):
        alger = Wilaya.objects.get(code="16")
        for name in ("Aïn M'lila", "Sidi Oran", "Oranaise", "Oran Ville"):
            Commune.objects.create(wilaya=alger, name_fr=name)
        Commune.objects.create(wilaya=alger, name_fr="Oran")
        names = lambda term: [  # noqa: E731
            c["name_fr"] for c in self.api.get("/api/communes/", {"search": term}).data["results"]]
        self.assertEqual(names("ain mlila"), ["Aïn M'lila"])
        self.assertEqual(names("oran"), ["Oran", "Oran Ville", "Oranaise", "Sidi Oran"])
        self.assertEqual(names("!!"), [])

    def test_nearest_in_the_sahara_accepts_long_distances(self):
        tam = Wilaya.objects.create(code="11", name_fr="Tamanrasset", is_active=True)
        Commune.objects.create(wilaya=tam, name_fr="Tamanrasset",
                               latitude=Decimal("22.788821"), longitude=Decimal("5.522780"))
        near = self.api.get("/api/communes/nearest/", {"lat": "23.6", "lng": "5.5"})  # ~90 km
        self.assertEqual((near.status_code, near.data["name_fr"]), (200, "Tamanrasset"))
        self.assertEqual(
            self.api.get("/api/communes/nearest/", {"lat": "25.5", "lng": "5.5"}).status_code, 404)


class LoadCommunesTests(TestCase):
    """Chargement des 69 wilayas et 1 541 communes."""

    def _load(self):
        call_command("load_commune_geo", stdout=StringIO())

    def test_empty_database_gets_the_whole_country(self):
        self._load()
        self.assertEqual(Wilaya.objects.filter(is_active=True).count(), 69)
        self.assertEqual(Commune.objects.count(), 1541)
        self.assertFalse(Commune.objects.filter(latitude=None).exists())
        self.assertFalse(Commune.objects.filter(name_ar="").exists())
        self.assertFalse(Wilaya.objects.filter(communes=None).exists())
        self.assertEqual(Commune.objects.filter(wilaya__code="16").count(), 57)
        self.assertEqual(Commune.objects.get(code_ons=542).wilaya.name_fr, "Barika")
        self._load()  # relancé : aucun doublon
        self.assertEqual((Wilaya.objects.count(), Commune.objects.count()), (69, 1541))

    def test_existing_data_is_kept(self):
        batna = Wilaya.objects.create(code="05", name_fr="Batna", is_active=False)
        barika = Commune.objects.create(wilaya=batna, name_fr="Barika", name_ar="اسم خاص")
        unused = Commune.objects.create(wilaya=batna, name_fr="Nara")
        used = Commune.objects.create(wilaya=batna, name_fr="Amentane")
        user = User.objects.create_user(phone="+213661234511", phone_verified=True)
        ClientProfile.objects.create(user=user, commune=used)
        self._load()
        barika.refresh_from_db()
        # même commune, rattachée à sa nouvelle wilaya ; le nom arabe déjà saisi reste
        self.assertEqual((barika.wilaya.code, barika.code_ons, barika.name_ar), ("60", 542, "اسم خاص"))
        batna.refresh_from_db()
        self.assertFalse(batna.is_active)  # fermée par l'administrateur : le reste
        self.assertFalse(Commune.objects.filter(pk=unused.pk).exists())
        self.assertTrue(Commune.objects.filter(pk=used.pk).exists())  # utilisée : gardée
