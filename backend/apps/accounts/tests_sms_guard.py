"""Protection contre le « pompage de SMS » : chaque SMS est payé par BRICOOL."""
from datetime import timedelta

from django.contrib.admin.sites import site
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import DeviceToken, InboundVerification, PhoneOTP, User

GUARD = dict(SMS_BACKEND="console", OTP_PER_PHONE_HOUR=50, OTP_PER_PHONE_DAY=3, OTP_UNUSED_MAX=3,
             OTP_DAILY_BUDGET=0, OTP_INBOUND_NUMBER="", OTP_INBOUND_SIGNING_KEY="",
             EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", OTP_ALERT_EMAIL="equipe@example.com",
             REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}})


@override_settings(**GUARD)
class SmsGuardTests(TestCase):
    def setUp(self):
        cache.clear()
        self.api = APIClient()

    def ask(self, phone="+213661000301", purpose="registration"):
        return self.api.post("/api/auth/otp/request/", {"phone": phone, "purpose": purpose}, format="json")

    def verify(self, phone, code):
        return self.api.post("/api/auth/otp/verify/", {"phone": phone, "code": code, "purpose": "registration",
                                                        "accept_privacy": True, "full_name": "Amine"}, format="json")

    def test_only_algerian_mobiles(self):
        for phone in ("+33612345678", "+21321000000", "+213900000000"):  # étranger, fixe d'Alger, faux mobile
            self.assertEqual(self.ask(phone).status_code, 400, phone)
        self.assertEqual(PhoneOTP.objects.count(), 0)  # aucun SMS payé
        for phone in ("0561000301", "0661000302", "+213771000303"):
            self.assertEqual(self.ask(phone).status_code, 200, phone)

    def test_codes_never_used_block_the_number_for_7_days(self):
        for _ in range(3):
            self.assertEqual(self.ask().status_code, 200)
        refused = self.ask()
        self.assertEqual(refused.status_code, 429)
        self.assertGreater(int(refused["Retry-After"]), 6 * 24 * 3600)
        self.assertEqual(PhoneOTP.objects.count(), 3)  # le 4e SMS n'est jamais parti
        PhoneOTP.objects.update(created_at=timezone.now() - timedelta(days=7, minutes=1))
        self.assertEqual(self.ask().status_code, 200)

    @override_settings(OTP_UNUSED_MAX=50)
    def test_three_codes_per_number_per_day(self):
        for _ in range(3):
            self.assertEqual(self.ask().status_code, 200)
        self.assertEqual(self.ask().status_code, 429)
        self.assertEqual(self.ask("+213661000399").status_code, 200)  # un autre numéro n'est pas puni
        PhoneOTP.objects.filter(phone="+213661000301").update(created_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(self.ask().status_code, 200)

    def test_a_used_code_proves_the_number(self):
        self.ask()
        self.ask()
        code = self.ask().data["debug_code"]  # 3e code : celui-là est recopié
        self.assertEqual(self.verify("+213661000301", code).status_code, 200)
        self.assertFalse(PhoneOTP.objects.filter(consumed_at__isnull=True).exists())
        PhoneOTP.objects.update(created_at=timezone.now() - timedelta(days=2))
        self.assertEqual(self.ask(purpose="login").status_code, 200)  # pas bloqué : c'est un vrai utilisateur

    @override_settings(OTP_DAILY_BUDGET=5, OTP_PER_PHONE_DAY=50)
    def test_daily_budget_with_alerts(self):
        for i in range(4):
            self.assertEqual(self.ask(f"+21366100040{i}").status_code, 200)
        self.assertEqual([m.subject for m in mail.outbox], ["BRICOOL — 80 % du budget de SMS du jour sont utilisés"])
        self.assertEqual(mail.outbox[0].to, ["equipe@example.com"])
        self.assertEqual(self.ask("+213661000404").status_code, 200)  # 5e : le dernier du budget
        refused = self.ask("+213661000405")
        self.assertEqual((refused.status_code, refused.data["code"]), (503, "sms_budget"))
        self.ask("+213661000406")
        self.assertEqual(PhoneOTP.objects.count(), 5)  # jamais plus que le budget
        self.assertEqual(len(mail.outbox), 2)  # une seule alerte « épuisé », pas une par demande
        self.assertIn("épuisé", mail.outbox[1].subject)
        # le lendemain, le budget repart
        PhoneOTP.objects.update(created_at=timezone.now() - timedelta(days=1))
        self.assertEqual(self.ask("+213661000407").status_code, 200)

    @override_settings(OTP_DAILY_BUDGET=1, OTP_INBOUND_NUMBER="+213550000000", OTP_INBOUND_SIGNING_KEY="cle")
    def test_budget_exhausted_switches_to_reverse_sms(self):
        self.assertNotIn("mode", self.ask("+213661000501").data)  # SMS normal
        r = self.ask("+213661000502")
        self.assertEqual((r.status_code, r.data["mode"]), (200, "inbound"))
        self.assertEqual(PhoneOTP.objects.count(), 1)  # aucun SMS payé en plus
        self.assertEqual(InboundVerification.objects.count(), 1)
        # le jeton est accepté même si le mode normal reste le mode du serveur
        wait = self.api.post("/api/auth/otp/inbound/verify/", {"token": r.data["token"], "accept_privacy": True},
                             format="json")
        self.assertEqual(wait.status_code, 202)

    @override_settings(OTP_PER_PHONE_DAY=50)
    def test_no_total_limit_by_default(self):
        for i in range(40):  # 40 personnes différentes le même jour : toutes reçoivent leur code
            self.assertEqual(self.ask(f"+2136610007{i:02d}").status_code, 200)
        self.assertEqual(mail.outbox, [])  # pas de plafond, donc pas d'alerte

    def test_login_for_unknown_number_sends_nothing(self):
        self.assertEqual(self.ask(purpose="login").status_code, 404)
        self.assertEqual(PhoneOTP.objects.count(), 0)

    def test_old_codes_are_kept_7_days_then_purged(self):
        from .privacy import purge

        self.ask()
        PhoneOTP.objects.update(created_at=timezone.now() - timedelta(days=6))
        purge()
        self.assertEqual(PhoneOTP.objects.count(), 1)
        PhoneOTP.objects.update(created_at=timezone.now() - timedelta(days=9))
        purge()
        self.assertEqual(PhoneOTP.objects.count(), 0)


class LogoutEverywhereTests(TestCase):
    def test_admin_button_logs_a_stolen_phone_out(self):
        admin = User.objects.create_superuser(phone="+213550000001", password="Un-Vrai-Mot2Passe")
        user = User.objects.create_user(phone="+213661000601", full_name="Victime", phone_verified=True)
        refresh = RefreshToken.for_user(user)
        DeviceToken.objects.create(user=user, token="push-telephone-vole", platform="android")
        self.client.force_login(admin)
        r = self.client.post("/admin/accounts/user/", {"action": "logout_everywhere", "_selected_action": [user.pk]})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(BlacklistedToken.objects.filter(token__user=user).exists())
        self.assertFalse(DeviceToken.objects.filter(user=user).exists())
        # l'ancien téléphone ne peut plus renouveler sa connexion
        again = APIClient().post("/api/auth/token/refresh/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(again.status_code, 401)
        self.assertIn("logout_everywhere", site._registry[User].actions)
        self.assertEqual(OutstandingToken.objects.filter(user=user).count(), 1)
