"""« Je suis arrivé » : présence vérifiée par GPS, points réservés puis définitifs ou rendus."""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.billing import services as billing
from apps.billing.models import PointEntry, PointsAccount
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.dispatch import send_wave
from apps.marketplace.models import Mission, Notification, ServiceRequest

from .tests import make_provider, make_user

ON_SITE = {"latitude": 36.729500, "longitude": 3.083500, "accuracy": 15}  # ~70 m de la demande
FAR_AWAY = {"latitude": 36.740000, "longitude": 3.083000, "accuracy": 15}  # ~1,2 km


@override_settings(
    REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}},
    POINTS_PER_CONTACT=25, POINTS_WELCOME_FREE=50, ARRIVAL_RADIUS_M=200,
    ARRIVAL_COMMUNE_RADIUS_M=3000, ARRIVAL_SETTLE_HOURS=48,
)
class ArrivalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        cls.kouba = Commune.objects.create(
            wilaya=cls.wilaya, name_fr="Kouba", latitude="36.729000", longitude="3.083000",
        )
        cls.plomberie = Category.objects.create(name_fr="Plomberie", order=1)

    def setUp(self):
        cache.clear()
        self.client_user = make_user(phone="+213661777888")
        self.prov_user, self.profile = make_provider("+213770777888", self.plomberie, [self.kouba])
        self.cc = APIClient(); self.cc.force_authenticate(self.client_user)
        self.pc = APIClient(); self.pc.force_authenticate(self.prov_user)

    # --- helpers -------------------------------------------------------
    def _accept(self, *, with_gps=True):
        coords = {"latitude": "36.729000", "longitude": "3.083000"} if with_gps else {}
        self.req = ServiceRequest.objects.create(
            client=self.client_user, category=self.plomberie, title="Fuite", description="d",
            wilaya=self.wilaya, commune=self.kouba, urgency="today", **coords,
        )
        self.req.publish()
        send_wave(self.req)
        q = self.pc.post("/api/quotes/", {"request": self.req.id, "amount": "4000", "lead_time_days": 1},
                         format="json")
        self.mission_id = self.cc.post(f"/api/quotes/{q.data['id']}/accept/").data["id"]

    def _post(self, client, action, body=None):
        return client.post(f"/api/missions/{self.mission_id}/{action}/", body or {}, format="json")

    def _account(self):
        return PointsAccount.objects.get(provider=self.profile)

    def _set_appointment(self, delta):
        Mission.objects.filter(pk=self.mission_id).update(scheduled_at=timezone.now() + delta)

    # --- arrivée -------------------------------------------------------
    def test_arrival_on_site_starts_mission_and_settles_points(self):
        self._accept()
        r = self._post(self.pc, "arrive", ON_SITE)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["status"], "in_progress")
        self.assertEqual(r.data["points_status"], "settled")
        self.assertLess(r.data["arrival_distance_m"], 100)
        self.assertTrue(Notification.objects.filter(recipient=self.client_user, type="mission_started").exists())
        # la mission peut maintenant être clôturée
        self.assertEqual(self._post(self.pc, "complete").data["status"], "completed")
        # une 2e pression ne change rien
        self.assertEqual(self._post(self.pc, "arrive", ON_SITE).status_code, 200)

    def test_arrival_too_far_is_refused(self):
        self._accept()
        r = self._post(self.pc, "arrive", FAR_AWAY)
        self.assertEqual((r.status_code, r.data["code"]), (400, "too_far"))
        self.assertGreater(int(r.data["distance_m"]), 1000)
        mission = Mission.objects.get(pk=self.mission_id)
        self.assertIsNone(mission.arrived_at)
        self.assertEqual(mission.status, "planned")

    def test_fake_gps_and_missing_gps_are_refused(self):
        self._accept()
        r = self._post(self.pc, "arrive", {**ON_SITE, "mocked": True})
        self.assertEqual((r.status_code, r.data["code"]), (400, "mock_location"))
        r = self._post(self.pc, "arrive", {})
        self.assertEqual((r.status_code, r.data["code"]), (400, "gps_required"))

    def test_only_the_provider_can_arrive(self):
        self._accept()
        self.assertEqual(self._post(self.cc, "arrive", ON_SITE).status_code, 403)

    def test_without_arrival_the_job_cannot_be_completed(self):
        self._accept()
        self.assertEqual(self._post(self.pc, "complete").status_code, 400)
        r = self._post(self.pc, "start")
        self.assertEqual((r.status_code, r.data["code"]), (400, "arrival_required"))

    def test_request_without_gps_uses_the_commune_centre(self):
        self._accept(with_gps=False)
        self.assertEqual(self._post(self.pc, "arrive", FAR_AWAY).status_code, 200)  # 1,2 km < 3 km

    # --- points --------------------------------------------------------
    def test_points_reserved_until_arrival(self):
        self._accept()
        self.assertEqual(self._account().free_points, 25)
        self.assertEqual(billing.summary(self.profile)["points_reserved"], 25)
        self._post(self.pc, "arrive", ON_SITE)
        self.assertEqual(billing.summary(self.profile)["points_reserved"], 0)
        self.assertEqual(self._account().free_points, 25)  # payés, pas rendus

    def test_client_cancels_points_are_refunded(self):
        self._accept()
        r = self._post(self.cc, "cancel")
        self.assertEqual(r.data["points_status"], "refunded")
        self.assertEqual(self._account().free_points, 50)
        self.assertTrue(PointEntry.objects.filter(kind="refund", mission_id=self.mission_id).exists())
        # pas de double remboursement
        billing.refund_contact(Mission.objects.get(pk=self.mission_id), "test")
        self.assertEqual(self._account().free_points, 50)

    def test_client_cancels_the_request_points_are_refunded(self):
        self._accept()
        r = self.cc.post(f"/api/requests/{self.req.id}/cancel/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(Mission.objects.get(pk=self.mission_id).status, "cancelled")
        self.assertEqual(self._account().free_points, 50)

    def test_request_cannot_be_cancelled_once_provider_is_there(self):
        self._accept()
        self._post(self.pc, "arrive", ON_SITE)
        self.assertEqual(self.cc.post(f"/api/requests/{self.req.id}/cancel/").status_code, 400)

    def test_provider_cancels_points_are_kept(self):
        self._accept()
        r = self._post(self.pc, "cancel")
        self.assertEqual(r.data["points_status"], "settled")
        self.assertEqual(self._account().free_points, 25)

    def test_after_48h_without_arrival_points_are_final(self):
        self._accept()
        self._set_appointment(-timedelta(hours=49))
        self.assertEqual(billing.summary(self.profile)["points_reserved"], 0)
        self._post(self.cc, "cancel")
        self.assertEqual(self._account().free_points, 25)

    def test_already_paid_points_come_back_as_free_points(self):
        account = billing.account_for(self.profile)
        account.free_points = 0
        account.save()
        self._accept()
        account = self._account()
        self.assertEqual(account.points_due, 25)
        account.points_due = 0  # le bricoleur a déjà payé ses points
        account.save()
        self._post(self.cc, "cancel")
        account = self._account()
        self.assertEqual((account.points_due, account.free_points), (0, 25))

    # --- client absent -------------------------------------------------
    def test_client_absent_cancels_and_refunds(self):
        self._accept()
        self._set_appointment(-timedelta(minutes=10))
        r = self._post(self.pc, "client-absent", ON_SITE)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data["status"], r.data["points_status"]), ("cancelled", "refunded"))
        self.assertIsNotNone(r.data["client_absent_at"])
        self.assertEqual(self._account().free_points, 50)

    def test_client_absent_needs_presence_and_the_appointment_time(self):
        self._accept()
        self._set_appointment(timedelta(days=1))
        self.assertEqual(self._post(self.pc, "client-absent", ON_SITE).status_code, 400)  # trop tôt
        self._set_appointment(-timedelta(minutes=10))
        r = self._post(self.pc, "client-absent", FAR_AWAY)
        self.assertEqual((r.status_code, r.data["code"]), (400, "too_far"))  # pas venu
        self.assertEqual(self._account().free_points, 25)
