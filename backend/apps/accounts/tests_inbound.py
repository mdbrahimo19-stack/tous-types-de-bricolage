import hashlib
import hmac
import json
import time

from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import InboundVerification, User

KEY = "cle-de-test"
PHONE = "+213661234567"
CFG = dict(OTP_MODE="inbound", OTP_INBOUND_NUMBER="+213550000000", OTP_INBOUND_SIGNING_KEY=KEY,
           OTP_INBOUND_TTL_SECONDS=600)


@override_settings(**CFG)
class InboundTests(TestCase):
    def setUp(self):
        cache.clear()
        self.api = APIClient()

    def start(self, purpose="registration", phone=PHONE):
        r = self.api.post("/api/auth/otp/request/", {"phone": phone, "purpose": purpose}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.data

    def sms(self, sender, message, key=KEY, event="sms:received", ts=None):
        ts = ts or str(int(time.time()))
        body = json.dumps({"event": event, "payload": {"sender": sender, "message": message}}).encode()
        sig = hmac.new(key.encode(), body + ts.encode(), hashlib.sha256).hexdigest()
        return self.client.post("/api/auth/otp/inbound/webhook/", body, content_type="application/json",
                                headers={"X-Timestamp": ts, "X-Signature": sig}).status_code

    def verify(self, token, **extra):
        data = {"token": token, "accept_privacy": True, "full_name": "Amine", **extra}
        return self.api.post("/api/auth/otp/inbound/verify/", data, format="json")

    def test_full_registration(self):
        s = self.start()
        self.assertEqual(s["sms_body"], f"BRICOOL {s['code']}")
        self.assertEqual(self.verify(s["token"]).status_code, 202)
        self.assertFalse(User.objects.exists())
        self.assertEqual(self.sms("0661234567", s["sms_body"]), 200)
        r = self.verify(s["token"])
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.data["created"])
        user = User.objects.get(phone=PHONE)
        self.assertTrue(user.phone_verified)
        self.assertEqual(self.verify(s["token"]).status_code, 400)  # usage unique

    def test_login_existing_account(self):
        User.objects.create_user(PHONE)
        s = self.start("login")
        self.sms(PHONE, s["code"])
        r = self.verify(s["token"])
        self.assertEqual((r.status_code, r.data["created"]), (200, False))

    def test_sms_from_another_phone_or_wrong_code(self):
        s = self.start()
        other = "111111" if s["code"] != "111111" else "222222"
        self.sms("+213661234568", s["sms_body"])
        self.sms(PHONE, f"BRICOOL {other}")
        self.sms("A0661234567", s["sms_body"])
        self.sms("BRICOOL", s["sms_body"])
        self.sms(PHONE, f"9{s['code']}")
        self.assertEqual(self.verify(s["token"]).status_code, 202)

    def test_victim_sms_does_not_open_someone_elses_session(self):
        attacker, victim = self.start(), self.start()
        if attacker["code"] == victim["code"]:
            self.skipTest("codes identiques")
        self.sms(PHONE, victim["sms_body"])
        self.assertEqual(self.verify(attacker["token"]).status_code, 202)
        self.assertEqual(self.verify(victim["token"]).status_code, 200)

    def test_bad_signature(self):
        s = self.start()
        self.assertEqual(self.sms(PHONE, s["sms_body"], key="autre"), 403)
        self.assertEqual(self.client.post("/api/auth/otp/inbound/webhook/", b"{}", content_type="application/json").status_code, 403)
        self.assertEqual(self.verify(s["token"]).status_code, 202)

    def test_replayed_old_call_is_ignored(self):
        s = self.start()
        self.assertEqual(self.sms(PHONE, s["sms_body"], ts=str(int(time.time()) - 16 * 60)), 200)
        self.assertEqual(self.sms(PHONE, s["sms_body"], ts="pas-un-nombre"), 200)
        self.assertEqual(self.verify(s["token"]).status_code, 202)
        self.assertEqual(self.sms(PHONE, s["sms_body"], ts=str(int(time.time()) - 60)), 200)
        self.assertEqual(self.verify(s["token"]).status_code, 200)

    def test_expired(self):
        s = self.start()
        InboundVerification.objects.update(expires_at=timezone.now())
        self.sms(PHONE, s["sms_body"])
        self.assertEqual(self.verify(s["token"]).status_code, 400)

    def test_privacy_is_required_before_using_the_code(self):
        s = self.start()
        self.sms(PHONE, s["sms_body"])
        self.assertEqual(self.verify(s["token"], accept_privacy=False).data["code"], "privacy_required")
        self.assertEqual(self.verify(s["token"]).status_code, 200)

    def test_personal_sms_is_neither_stored_nor_logged(self):
        self.start()
        with self.assertNoLogs("ttb.sms"):
            self.assertEqual(self.sms("Banque", "Votre code est 123456"), 200)
        self.assertEqual(InboundVerification.objects.filter(verified_at__isnull=False).count(), 0)

    def test_missing_configuration(self):
        with override_settings(OTP_INBOUND_SIGNING_KEY=""):
            r = self.api.post("/api/auth/otp/request/", {"phone": PHONE}, format="json")
        self.assertEqual(r.status_code, 503)

    def test_disabled_mode(self):
        with override_settings(OTP_MODE="send", OTP_INBOUND_SIGNING_KEY=""):
            self.assertEqual(self.sms(PHONE, "BRICOOL 123456"), 404)

    def test_simulation_only_in_debug(self):
        s = self.start()
        with self.assertRaises(CommandError):
            call_command("simulate_inbound_sms", PHONE, s["code"])
        with override_settings(DEBUG=True):
            call_command("simulate_inbound_sms", "0661234567", s["sms_body"])
        self.assertEqual(self.verify(s["token"]).status_code, 200)

    def test_foreign_number_is_refused(self):
        r = self.api.post("/api/auth/otp/request/", {"phone": "+33612345678"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_commune_and_terms_are_saved_like_a_normal_signup(self):
        from apps.locations.models import Commune, Wilaya

        wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        commune = Commune.objects.create(wilaya=wilaya, name_fr="Ouled Fayet")
        s = self.start()
        self.sms(PHONE, s["sms_body"])
        r = self.verify(s["token"], commune=commune.id, accept_client_terms=True, language="en")
        self.assertEqual(r.status_code, 200, r.content)
        user = User.objects.get(phone=PHONE)
        self.assertEqual((user.client_profile.commune_id, user.language), (commune.id, "en"))
        self.assertTrue(user.client_terms_version)
