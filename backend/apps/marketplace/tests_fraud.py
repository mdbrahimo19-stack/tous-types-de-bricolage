"""Anti-complicité : limites de points rendus, même couple, contestation d'absence, faux avis."""
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.billing.models import PointEntry, PointsAccount
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.dispatch import send_wave
from apps.marketplace.models import Mission, Review, ServiceRequest, SuspiciousEvent

from .tests import make_provider, make_user

ON_SITE = {"latitude": 36.729500, "longitude": 3.083500, "accuracy": 15}


@override_settings(
    REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}},
    POINTS_PER_CONTACT=25, POINTS_WELCOME_FREE=100, REFUNDS_PER_MONTH=2, CONTEST_ABSENCE_HOURS=48,
    FAKE_REVIEW_RADIUS_M=100, PAYMENTS_NOTIFY_EMAIL="admin@example.com",
)
class FraudTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        cls.kouba = Commune.objects.create(
            wilaya=cls.wilaya, name_fr="Kouba", latitude="36.729000", longitude="3.083000",
        )
        cls.plomberie = Category.objects.create(name_fr="Plomberie", order=1)

    def setUp(self):
        cache.clear()
        self.prov_user, self.profile = make_provider("+213770111222", self.plomberie, [self.kouba])
        self.pc = APIClient(); self.pc.force_authenticate(self.prov_user)
        self.client_user, self.cc = self._client("+213661111222")

    # --- helpers -------------------------------------------------------
    def _client(self, phone):
        user = make_user(phone=phone)
        api = APIClient(); api.force_authenticate(user)
        return user, api

    def _mission(self, cc=None, client_user=None):
        req = ServiceRequest.objects.create(
            client=client_user or self.client_user, category=self.plomberie, title="Fuite", description="d",
            wilaya=self.wilaya, commune=self.kouba, urgency="today", latitude="36.729000", longitude="3.083000",
        )
        req.publish()
        send_wave(req)
        q = self.pc.post("/api/quotes/", {"request": req.id, "amount": "4000", "lead_time_days": 1}, format="json")
        return (cc or self.cc).post(f"/api/quotes/{q.data['id']}/accept/").data["id"]

    def _free_points(self):
        return PointsAccount.objects.get(provider=self.profile).free_points

    def _events(self, kind):
        return SuspiciousEvent.objects.filter(kind=kind, provider=self.prov_user).count()

    # --- 1 et 2 : points rendus --------------------------------------
    def test_same_client_cancelling_twice_gets_no_second_refund(self):
        self.cc.post(f"/api/missions/{self._mission()}/cancel/")
        self.assertEqual(self._free_points(), 100)  # 1re annulation : rendus
        r = self.cc.post(f"/api/missions/{self._mission()}/cancel/")
        self.assertEqual(r.data["points_status"], "settled")
        self.assertEqual(self._free_points(), 75)  # 2e annulation du même couple : gardés
        self.assertEqual(self._events("same_pair"), 1)
        self.assertIn("hors de l'application", mail.outbox[-1].body)

    def test_at_most_two_refunds_per_month(self):
        for i in range(3):
            user, api = self._client(f"+21366122233{i}")
            api.post(f"/api/missions/{self._mission(api, user)}/cancel/")
        self.assertEqual(self._free_points(), 75)  # 2 rendus, le 3e non
        self.assertEqual(self._events("refund_limit"), 1)

    def test_old_refunds_do_not_count(self):
        for i in range(2):
            user, api = self._client(f"+21366122244{i}")
            api.post(f"/api/missions/{self._mission(api, user)}/cancel/")
        PointEntry.objects.filter(kind="refund").update(created_at=timezone.now() - timedelta(days=31))
        user, api = self._client("+213661222449")
        api.post(f"/api/missions/{self._mission(api, user)}/cancel/")
        self.assertEqual(self._free_points(), 100)
        self.assertEqual(self._events("refund_limit"), 0)

    # --- 3 : « client absent » contesté --------------------------------
    def _absent(self):
        mission_id = self._mission()
        Mission.objects.filter(pk=mission_id).update(scheduled_at=timezone.now() - timedelta(minutes=10))
        r = self.pc.post(f"/api/missions/{mission_id}/client-absent/", ON_SITE, format="json")
        self.assertEqual(r.data["points_status"], "refunded", r.content)
        return mission_id

    def test_client_contests_absence_points_taken_back(self):
        mission_id = self._absent()
        self.assertEqual(self._free_points(), 100)
        self.assertEqual(self.pc.post(f"/api/missions/{mission_id}/contest-absence/").status_code, 403)
        r = self.cc.post(f"/api/missions/{mission_id}/contest-absence/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNotNone(r.data["absence_contested_at"])
        self.assertEqual(r.data["points_status"], "settled")
        self.assertEqual(self._free_points(), 75)
        self.assertEqual(self._events("absence_contested"), 1)
        # une seule contestation
        self.assertEqual(self.cc.post(f"/api/missions/{mission_id}/contest-absence/").status_code, 400)
        self.assertEqual(self._free_points(), 75)

    def test_contest_deadline(self):
        mission_id = self._absent()
        Mission.objects.filter(pk=mission_id).update(client_absent_at=timezone.now() - timedelta(hours=49))
        self.assertEqual(self.cc.post(f"/api/missions/{mission_id}/contest-absence/").status_code, 400)

    def test_contest_when_points_were_already_paid(self):
        mission_id = self._absent()
        PointsAccount.objects.filter(provider=self.profile).update(free_points=10)
        self.cc.post(f"/api/missions/{mission_id}/contest-absence/")
        account = PointsAccount.objects.get(provider=self.profile)
        self.assertEqual((account.free_points, account.points_due), (0, 15))

    # --- 4 : faux avis ------------------------------------------------
    def _completed(self):
        mission_id = self._mission()
        self.pc.post(f"/api/missions/{mission_id}/arrive/", ON_SITE, format="json")
        self.pc.post(f"/api/missions/{mission_id}/complete/")
        return mission_id

    def _review(self, mission_id):
        r = self.cc.post(f"/api/missions/{mission_id}/review/", {"rating": 5, "comment": "Parfait"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return Review.objects.get(mission_id=mission_id)

    def test_normal_review_counts(self):
        review = self._review(self._completed())
        self.assertEqual(review.moderation_status, "approved")
        self.assertEqual(self._events("fake_review"), 0)

    def test_review_from_the_same_phone_waits_for_admin(self):
        self.assertEqual(self.pc.post("/api/devices/", {"token": "tel-commun"}, format="json").status_code, 201)
        self.assertEqual(self.cc.post("/api/devices/", {"token": "tel-commun"}, format="json").status_code, 201)
        review = self._review(self._completed())
        self.assertEqual(review.moderation_status, "pending")
        self.assertEqual(self._events("fake_review"), 1)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.reviews_count, 0)
        self.assertIn("même téléphone", mail.outbox[-1].body)

    def test_review_for_a_job_at_the_providers_own_address_waits_for_admin(self):
        self.profile.latitude, self.profile.longitude = "36.729100", "3.083100"
        self.profile.save()
        review = self._review(self._completed())
        self.assertEqual(review.moderation_status, "pending")
        self.assertEqual(self._events("fake_review"), 1)
