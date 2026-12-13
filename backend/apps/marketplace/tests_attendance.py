"""« L'artisan est-il venu ? » : question au client, alerte admin, suspension après 3 absences."""
from datetime import timedelta
from io import StringIO

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import ProviderProfile
from apps.billing.models import PointsAccount
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.dispatch import send_wave
from apps.marketplace.models import Mission, Notification, ServiceRequest

from .tests import make_provider, make_user


@override_settings(
    REST_FRAMEWORK={"DEFAULT_THROTTLE_CLASSES": [], "DEFAULT_THROTTLE_RATES": {}},
    POINTS_PER_CONTACT=25, POINTS_WELCOME_FREE=100, ATTENDANCE_ASK_AFTER_MINUTES=60,
    NO_SHOW_SUSPEND_AT=3, PAYMENTS_NOTIFY_EMAIL="admin@example.com",
)
class AttendanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        cls.kouba = Commune.objects.create(
            wilaya=cls.wilaya, name_fr="Kouba", latitude="36.729000", longitude="3.083000",
        )
        cls.plomberie = Category.objects.create(name_fr="Plomberie", order=1)

    def setUp(self):
        cache.clear()
        self.client_user = make_user(phone="+213661999000")
        self.prov_user, self.profile = make_provider("+213770999000", self.plomberie, [self.kouba])
        self.cc = APIClient(); self.cc.force_authenticate(self.client_user)
        self.pc = APIClient(); self.pc.force_authenticate(self.prov_user)

    def _mission(self, *, hours_ago=2):
        """Mission acceptée dont le rendez-vous était il y a `hours_ago` heures."""
        req = ServiceRequest.objects.create(
            client=self.client_user, category=self.plomberie, title="Fuite", description="d",
            wilaya=self.wilaya, commune=self.kouba, urgency="today", latitude="36.729000", longitude="3.083000",
        )
        req.publish()
        send_wave(req)
        q = self.pc.post("/api/quotes/", {"request": req.id, "amount": "4000", "lead_time_days": 1}, format="json")
        mission_id = self.cc.post(f"/api/quotes/{q.data['id']}/accept/").data["id"]
        Mission.objects.filter(pk=mission_id).update(scheduled_at=timezone.now() - timedelta(hours=hours_ago))
        return mission_id

    def _answer(self, mission_id, came, client=None):
        return (client or self.cc).post(f"/api/missions/{mission_id}/attendance/", {"came": came}, format="json")

    def _questions(self):
        return Notification.objects.filter(recipient=self.client_user, type="attendance_question").count()

    def _ask(self):
        call_command("ask_attendance", stdout=StringIO())

    # --- envoi de la question -----------------------------------------
    def test_question_sent_once_an_hour_after_a_missed_appointment(self):
        self._mission(hours_ago=2)
        self._mission(hours_ago=0.5)  # trop tôt
        self._ask()
        self.assertEqual(self._questions(), 1)
        self._ask()
        self.assertEqual(self._questions(), 1)  # jamais deux fois

    def test_no_question_when_the_provider_arrived(self):
        mission_id = self._mission(hours_ago=2)
        Mission.objects.filter(pk=mission_id).update(arrived_at=timezone.now(), status="in_progress")
        self._ask()
        self.assertEqual(self._questions(), 0)

    # --- réponses -----------------------------------------------------
    def test_yes_keeps_the_mission(self):
        mission_id = self._mission()
        r = self._answer(mission_id, True)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data["client_says_came"], r.data["status"]), (True, "planned"))
        self.assertEqual(len(mail.outbox), 0)

    def test_no_cancels_alerts_admin_and_keeps_points(self):
        mission_id = self._mission()
        r = self._answer(mission_id, False)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data["client_says_came"], r.data["status"]), (False, "cancelled"))
        self.assertEqual(ServiceRequest.objects.get(mission__id=mission_id).status, "cancelled")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("n'est pas venu", mail.outbox[0].body)
        self.assertTrue(Notification.objects.filter(recipient=self.prov_user, type="no_show_reported").exists())
        self.assertEqual(PointsAccount.objects.get(provider=self.profile).free_points, 75)  # pas rendus

    def test_three_no_shows_suspend_the_provider(self):
        for _ in range(2):
            self._answer(self._mission(), False)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.verification_status, "approved")
        self._answer(self._mission(), False)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.verification_status, ProviderProfile.Verification.PENDING)
        self.assertIn("3 absences", self.profile.verification_notes)
        self.assertIn("SUSPENDU", mail.outbox[-1].body)
        self.assertTrue(Notification.objects.filter(recipient=self.prov_user, type="account_suspended").exists())
        # suspendu : il ne peut plus envoyer de devis
        req = ServiceRequest.objects.create(
            client=self.client_user, category=self.plomberie, title="Autre", description="d",
            wilaya=self.wilaya, commune=self.kouba, urgency="today",
        )
        req.publish()
        r = self.pc.post("/api/quotes/", {"request": req.id, "amount": "100", "lead_time_days": 1}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_answer_rules(self):
        mission_id = self._mission(hours_ago=-24)  # rendez-vous demain
        self.assertEqual(self._answer(mission_id, False).status_code, 400)  # trop tôt
        Mission.objects.filter(pk=mission_id).update(scheduled_at=timezone.now() - timedelta(hours=2))
        self.assertEqual(self._answer(mission_id, False, client=self.pc).status_code, 403)  # pas le client
        self.assertEqual(self._answer(mission_id, "non").status_code, 400)  # réponse invalide
        self.assertEqual(self._answer(mission_id, True).status_code, 200)
        self.assertEqual(self._answer(mission_id, False).status_code, 400)  # une seule réponse

    # --- « Travail effectué ? » ----------------------------------------
    def _work(self, mission_id, done, client=None):
        return (client or self.cc).post(f"/api/missions/{mission_id}/work/", {"done": done}, format="json")

    def _arrived(self, mission_id, *, hours_ago=1):
        Mission.objects.filter(pk=mission_id).update(
            arrived_at=timezone.now() - timedelta(hours=hours_ago), status="in_progress",
        )

    def _missions_count(self):
        self.profile.refresh_from_db()
        return self.profile.missions_count

    def test_work_done_completes_the_mission(self):
        mission_id = self._mission()
        r = self._work(mission_id, True)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data["status"], r.data["client_says_done"]), ("completed", True))
        self.assertEqual((r.data["work_open"], r.data["points_status"]), (False, "settled"))
        self.assertEqual(ServiceRequest.objects.get(mission__id=mission_id).status, "completed")
        self.assertEqual(self._missions_count(), 1)
        self.assertEqual(self._work(mission_id, False).status_code, 400)  # une seule réponse

    def test_work_not_done_cancels_and_alerts_admin_without_no_show(self):
        mission_id = self._mission()
        self._arrived(mission_id)
        self.pc.post(f"/api/missions/{mission_id}/complete/")  # l'artisan se dit terminé
        self.assertEqual(self._missions_count(), 1)
        r = self._work(mission_id, False)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual((r.data["status"], r.data["client_says_done"]), ("cancelled", False))
        self.assertEqual(self._missions_count(), 0)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("pas effectué", mail.outbox[0].body)
        self.assertFalse(Notification.objects.filter(recipient=self.prov_user, type="no_show_reported").exists())
        self.assertEqual(PointsAccount.objects.get(provider=self.profile).free_points, 75)  # pas rendus

    def test_work_rules(self):
        mission_id = self._mission(hours_ago=-24)
        self.assertEqual(self._work(mission_id, True).status_code, 400)  # rendez-vous demain
        Mission.objects.filter(pk=mission_id).update(scheduled_at=timezone.now() - timedelta(hours=2))
        self.assertEqual(self._work(mission_id, True, client=self.pc).status_code, 403)
        self.assertEqual(self._work(mission_id, "oui").status_code, 400)

    def test_silence_means_done_after_the_delay(self):
        mission_id = self._mission()
        self._arrived(mission_id)
        self.pc.post(f"/api/missions/{mission_id}/complete/")
        self._ask()
        self.assertEqual(self._questions(), 0)  # déjà demandé à la clôture
        self.assertIsNone(Mission.objects.get(pk=mission_id).work_auto_confirmed_at)  # trop tôt
        Mission.objects.filter(pk=mission_id).update(attendance_asked_at=timezone.now() - timedelta(hours=49))
        self._ask()
        mission = Mission.objects.get(pk=mission_id)
        self.assertEqual((mission.status, mission.client_says_done), ("completed", None))
        self.assertIsNotNone(mission.work_auto_confirmed_at)
        self.assertEqual(self._work(mission_id, False).status_code, 400)  # délai passé
        # l'avis reste possible
        r = self.cc.post(f"/api/missions/{mission_id}/review/", {"rating": 2, "comment": "moyen"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self._ask()
        self.assertEqual(Notification.objects.filter(recipient=self.client_user, type="work_auto_confirmed").count(), 1)

    def test_silence_without_gps_arrival_does_not_raise_reputation(self):
        mission_id = self._mission(hours_ago=60)
        self._ask()
        self.assertEqual(Mission.objects.get(pk=mission_id).status, "planned")  # la question part d'abord
        Mission.objects.filter(pk=mission_id).update(attendance_asked_at=timezone.now() - timedelta(hours=49))
        self._ask()
        self.assertEqual(Mission.objects.get(pk=mission_id).status, "completed")
        self.assertEqual(self._missions_count(), 0)

    def test_new_appointment_restarts_the_delay(self):
        mission_id = self._mission()
        Mission.objects.filter(pk=mission_id).update(attendance_asked_at=timezone.now() - timedelta(hours=49))
        when = (timezone.now() + timedelta(days=1)).isoformat()
        self.cc.post(f"/api/missions/{mission_id}/schedule/", {"scheduled_at": when}, format="json")
        self._ask()
        self.assertEqual(Mission.objects.get(pk=mission_id).status, "planned")

    def test_long_job_is_asked_a_day_after_arrival(self):
        mission_id = self._mission()
        self._arrived(mission_id, hours_ago=3)
        self._ask()
        self.assertEqual(self._questions(), 0)
        self._arrived(mission_id, hours_ago=25)
        self._ask()
        self.assertEqual(self._questions(), 1)

    def test_paid_mission_is_not_questioned(self):
        mission_id = self._mission()
        self._arrived(mission_id)
        self.pc.post(f"/api/missions/{mission_id}/complete/")
        r = self.cc.post(f"/api/missions/{mission_id}/pay/")
        self.assertFalse(r.data["work_open"])
        self.assertEqual(self._work(mission_id, False).status_code, 400)

    def test_no_answer_after_gps_arrival(self):
        mission_id = self._mission()
        Mission.objects.filter(pk=mission_id).update(arrived_at=timezone.now(), status="in_progress")
        self.assertEqual(self._answer(mission_id, False).status_code, 400)
