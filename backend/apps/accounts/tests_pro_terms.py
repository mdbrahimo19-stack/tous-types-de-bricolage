"""Conditions d'utilisation des professionnels : page publique, acceptation, blocage des devis."""
from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.dispatch import send_wave
from apps.marketplace.models import ServiceRequest
from apps.marketplace.tests import make_provider, make_user


@override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}})
class ProTermsTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_page_is_public_in_three_languages(self):
        resp = self.client.get("/conditions-professionnels/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        for anchor in ('id="fr"', 'id="ar"', 'id="en"'):
            self.assertIn(anchor, html)
        self.assertIn(settings.PRO_TERMS_VERSION, html)

    @override_settings(WORK_AUTO_CONFIRM_HOURS=71, NO_SHOW_SUSPEND_AT=9, ARRIVAL_SETTLE_HOURS=53)
    def test_page_states_the_real_mission_rules(self):
        html = self.client.get("/conditions-professionnels/").content.decode()
        for text in ("71 heures", "9 absences", "53 heures", "71 hours", "9 absences reported", "71 ساعة"):
            self.assertIn(text, html)

    def test_client_never_needs_pro_terms(self):
        api = APIClient()
        api.force_authenticate(make_user(phone="+213661000050"))
        self.assertFalse(api.get("/api/auth/me/").data["pro_terms_required"])

    def test_provider_accepts_current_version(self):
        user = User.objects.create_user(phone="+213661000051", phone_verified=True, is_provider=True)
        api = APIClient()
        api.force_authenticate(user)
        self.assertTrue(api.get("/api/auth/me/").data["pro_terms_required"])
        resp = api.post("/api/auth/me/pro-terms/")
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.data["pro_terms_required"])
        user.refresh_from_db()
        self.assertEqual(user.pro_terms_version, settings.PRO_TERMS_VERSION)
        self.assertIsNotNone(user.pro_terms_accepted_at)

    def test_quote_refused_until_terms_accepted(self):
        wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        kouba = Commune.objects.create(wilaya=wilaya, name_fr="Kouba")
        plomberie = Category.objects.create(name_fr="Plomberie", order=1)
        client = make_user(phone="+213661000052")
        provider, _ = make_provider("+213661000053", plomberie, [kouba])
        provider.pro_terms_version = ""
        provider.save(update_fields=["pro_terms_version"])
        req = ServiceRequest.objects.create(
            client=client, category=plomberie, title="Fuite", description="desc",
            wilaya=wilaya, commune=kouba, latitude="36.72", longitude="3.09", urgency="today",
        )
        req.publish()
        send_wave(req)

        api = APIClient()
        api.force_authenticate(provider)
        body = {"request": req.id, "amount": "3000", "lead_time_days": 1}
        refused = api.post("/api/quotes/", body, format="json")
        self.assertEqual(refused.status_code, 403)
        self.assertEqual(refused.data["code"], "pro_terms_required")

        self.assertEqual(api.post("/api/auth/me/pro-terms/").status_code, 200)
        accepted = api.post("/api/quotes/", body, format="json")
        self.assertEqual(accepted.status_code, 201, accepted.content)
