"""Conditions d'utilisation des clients : page publique, acceptation, blocage de la publication."""
from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.models import ServiceRequest

PHONE = "+213661000070"


@override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}})
class ClientTermsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.api = APIClient()

    @override_settings(WORK_AUTO_CONFIRM_HOURS=71)
    def test_page_is_public_in_three_languages(self):
        resp = self.client.get("/conditions-clients/")
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        for text in ('id="fr"', 'id="ar"', 'id="en"', settings.CLIENT_TERMS_VERSION,
                     "71 heures", "71 ساعة", "71 hours"):
            self.assertIn(text, html)

    def _register(self, **extra):
        code = self.api.post("/api/auth/otp/request/", {"phone": PHONE, "purpose": "registration"},
                             format="json").data["debug_code"]
        body = {"phone": PHONE, "code": code, "purpose": "registration", "accept_privacy": True, **extra}
        return self.api.post("/api/auth/otp/verify/", body, format="json")

    @override_settings(OTP_EXPOSE_IN_RESPONSE=True)
    def test_accepted_at_registration_with_proof(self):
        resp = self._register(accept_client_terms=True)
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertFalse(resp.data["user"]["client_terms_required"])
        user = User.objects.get(phone=PHONE)
        self.assertEqual(user.client_terms_version, settings.CLIENT_TERMS_VERSION)
        self.assertIsNotNone(user.client_terms_accepted_at)

    @override_settings(OTP_EXPOSE_IN_RESPONSE=True)
    def test_registration_without_the_box_still_has_to_accept(self):
        self.assertTrue(self._register().data["user"]["client_terms_required"])

    def test_publishing_is_refused_until_terms_are_accepted(self):
        wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        kouba = Commune.objects.create(wilaya=wilaya, name_fr="Kouba")
        category = Category.objects.create(name_fr="Plomberie", order=1)
        user = User.objects.create_user(phone=PHONE, phone_verified=True)
        self.api.force_authenticate(user)
        body = {"category": category.id, "title": "Fuite", "description": "desc", "wilaya": wilaya.id,
                "commune": kouba.id, "urgency": "today", "publish_now": True}
        refused = self.api.post("/api/requests/", body, format="json")
        self.assertEqual(refused.status_code, 403, refused.content)
        self.assertEqual(refused.data["code"], "client_terms_required")
        self.assertFalse(ServiceRequest.objects.exists())  # pas de brouillon orphelin

        draft = self.api.post("/api/requests/", {**body, "publish_now": False}, format="json")
        self.assertEqual(draft.status_code, 201, draft.content)
        publish = f"/api/requests/{draft.data['id']}/publish/"
        self.assertEqual(self.api.post(publish).status_code, 403)

        self.assertFalse(self.api.post("/api/auth/me/client-terms/").data["client_terms_required"])
        self.assertEqual(self.api.post(publish).status_code, 200)

    @override_settings(PUSH_BACKEND="fcm", AI_ENABLED=False)
    def test_privacy_page_says_notifications_go_through_google(self):
        html = self.client.get("/confidentialite/").content.decode().replace("&#x27;", "'")
        self.assertEqual(html.count("Google Firebase"), 3)  # les trois langues
        self.assertIn("Aucune autre donnée personnelle", html)
        self.assertNotIn("Aucune donnée personnelle n'est transférée", html)
        self.assertNotIn("Anthropic", html)

    @override_settings(PUSH_BACKEND="fcm", AI_ENABLED=True)
    def test_privacy_page_says_messages_and_reviews_go_to_the_ai(self):
        html = self.client.get("/confidentialite/").content.decode().replace("&#x27;", "'")
        # nommé dans « Qui voit vos données » et dans « Transferts », dans les trois langues
        self.assertEqual(html.count("Anthropic"), 6)
        self.assertIn("contrôle automatique des messages échangés entre clients et artisans et des avis", html)
        self.assertIn("المراقبة الآلية للرسائل", html)
        self.assertIn("automatic review of messages", html)
