"""Pièces de vérification, « Nous contacter », favoris, nom du profil et liste des notifications."""
import io
import os
import shutil
import tempfile
from datetime import timedelta

from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts import privacy
from apps.accounts.models import ContactMessage, FavoriteProvider, PhoneOTP, ProviderDocument, ProviderProfile, User
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.models import AuditLog, Conversation, Notification, ServiceRequest
from apps.marketplace.notifications import notify

TMP_PRIVATE = tempfile.mkdtemp()


def photo(exif=None):
    buf = io.BytesIO()
    extra = {"exif": exif} if exif else {}
    Image.new("RGB", (60, 40), (200, 90, 10)).save(buf, format="JPEG", **extra)
    return SimpleUploadedFile("carte-de-karim.jpg", buf.getvalue(), content_type="image/jpeg")


def make_pro(phone, status="pending", name="Karim Test"):
    user = User.objects.create_user(phone=phone, full_name=name, phone_verified=True, is_provider=True)
    return ProviderProfile.objects.create(user=user, verification_status=status)


def admin_browser():
    web = Client()
    web.force_login(User.objects.create_superuser(phone="+213661000299", password="motdepasse-test-9"))
    return web


@override_settings(PRIVATE_MEDIA_ROOT=TMP_PRIVATE, PAYMENTS_NOTIFY_EMAIL="equipe@example.com")
class VerificationDocumentTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_PRIVATE, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.profile = make_pro("+213661000201")
        self.user = self.profile.user
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def _send(self, kind="id_front", file=None):
        return self.api.post("/api/auth/me/documents/", {"kind": kind, "file": file or photo()}, format="multipart")

    def test_file_is_private_and_hidden_metadata_is_removed(self):
        exif = Image.Exif()
        exif[0x010F] = "MarqueSecrete"
        resp = self._send(file=photo(exif=exif))
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertNotIn("file", resp.data)
        doc = ProviderDocument.objects.get()
        self.assertTrue(doc.file.path.startswith(os.path.abspath(TMP_PRIVATE)))
        self.assertNotIn("karim", doc.file.name)
        with open(doc.file.path, "rb") as f:
            self.assertNotIn(b"MarqueSecrete", f.read())
        with self.assertRaises(ValueError):
            doc.file.url
        self.assertEqual(self.client.get(f"/media/{doc.file.name}").status_code, 404)

    def test_only_one_email_for_a_group_of_documents(self):
        self._send("id_front")
        self._send("id_back")
        self.assertEqual(len(mail.outbox), 1)

    def test_new_photo_replaces_the_old_one_and_its_file(self):
        self._send()
        old = ProviderDocument.objects.get().file.path
        self._send()
        self.assertEqual(ProviderDocument.objects.count(), 1)
        self.assertFalse(os.path.exists(old))

    def test_limits(self):
        for _ in range(ProviderDocument.MAX_DIPLOMAS):
            self.assertEqual(self._send("diploma").status_code, 201)
        self.assertEqual(self._send("diploma").status_code, 400)
        fake = SimpleUploadedFile("x.jpg", b"pas une image", content_type="image/jpeg")
        self.assertEqual(self._send(file=fake).status_code, 400)
        self.assertEqual(self._send(kind="autre").status_code, 400)

    def test_client_account_cannot_send(self):
        self.api.force_authenticate(User.objects.create_user(phone="+213661000202"))
        self.assertEqual(self._send().status_code, 403)

    def test_cannot_touch_documents_of_someone_else_or_accepted_ones(self):
        self._send()
        doc = ProviderDocument.objects.get()
        self.api.force_authenticate(make_pro("+213661000203").user)
        self.assertEqual(self.api.delete(f"/api/auth/me/documents/{doc.pk}/").status_code, 404)
        self.assertEqual(self.api.get("/api/auth/me/documents/").data, [])
        self.api.force_authenticate(self.user)
        ProviderDocument.objects.update(status="approved")
        self.assertEqual(self.api.delete(f"/api/auth/me/documents/{doc.pk}/").status_code, 400)
        self.assertEqual(self._send().status_code, 400)

    def test_image_opens_only_for_admin_and_is_logged(self):
        self._send()
        doc = ProviderDocument.objects.get()
        url = f"/admin/accounts/providerdocument/{doc.pk}/image/"
        self.assertEqual(self.client.get(url).status_code, 302)  # vers la page de connexion
        limited = Client()  # membre de l'équipe sans ce droit
        limited.force_login(User.objects.create_user(phone="+213661000298", is_staff=True))
        self.assertEqual(limited.get(url).status_code, 403)
        resp = admin_browser().get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("no-store", resp["Cache-Control"])
        # lire jusqu'au bout plutôt que resp.close(), qui ferme la connexion PostgreSQL du test
        self.assertTrue(b"".join(resp.streaming_content))
        self.assertEqual(AuditLog.objects.filter(action="document_opened").count(), 1)

    def test_admin_decides_on_the_artisan_page(self):
        self._send()
        doc = ProviderDocument.objects.get()
        web = admin_browser()
        page = f"/admin/accounts/providerprofile/{self.profile.pk}/change/"
        self.assertContains(web.get(page), f"/providerdocument/{doc.pk}/image/")
        resp = web.post(page, {
            "user": self.user.pk, "legal_status": "non_declare", "years_experience": 0, "radius_km": 10,
            "verification_status": "rejected", "rating_avg": 0, "reviews_count": 0, "missions_count": 0,
            "documents-TOTAL_FORMS": 1, "documents-INITIAL_FORMS": 1, "documents-0-id": doc.pk,
            "documents-0-provider": self.profile.pk, "documents-0-status": "rejected",
            "documents-0-reject_reason": "Photo floue",
            "portfolio-TOTAL_FORMS": 0, "portfolio-INITIAL_FORMS": 0,
        })
        self.assertEqual(resp.status_code, 302)
        doc.refresh_from_db()
        self.assertIsNotNone(doc.reviewed_at)
        notes = dict(Notification.objects.filter(recipient=self.user).values_list("type", "body"))
        self.assertIn("Photo floue", notes["document_rejected"])
        self.assertIn("account_rejected", notes)

    def test_approving_from_the_list_notifies_once(self):
        web = admin_browser()
        body = {"action": "approve_selected", "_selected_action": [self.profile.pk]}
        web.post("/admin/accounts/providerprofile/", body)
        web.post("/admin/accounts/providerprofile/", body)
        self.profile.refresh_from_db()
        self.assertTrue(self.profile.is_verified)
        self.assertIsNotNone(self.profile.verified_at)
        self.assertEqual(Notification.objects.filter(type="account_approved").count(), 1)

    def test_images_are_erased_after_the_decision_but_the_result_stays(self):
        self._send()
        doc = ProviderDocument.objects.get()
        path = doc.file.path
        privacy.purge()
        self.assertTrue(os.path.exists(path))  # pas encore de décision
        ProviderDocument.objects.update(status="approved", reviewed_at=timezone.now() - timedelta(days=31))
        privacy.purge()
        self.assertFalse(os.path.exists(path))
        doc.refresh_from_db()
        self.assertEqual((doc.status, doc.file.name), ("approved", ""))

    def test_deleting_the_account_erases_the_images(self):
        self._send()
        path = ProviderDocument.objects.get().file.path
        self.assertEqual(len(privacy.export_user_data(self.user)["pieces_verification"]), 1)
        privacy.anonymize_user(self.user)
        self.assertFalse(os.path.exists(path))
        self.assertFalse(ProviderDocument.objects.exists())


@override_settings(PAYMENTS_NOTIFY_EMAIL="equipe@example.com")
class ContactTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(phone="+213661000211", full_name="Amine", language="ar")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def _send(self, body="Mon message de test"):
        cache.clear()  # limite de fréquence remise à zéro
        return self.api.post("/api/auth/contact/", {"topic": "bug", "body": body}, format="json")

    def test_message_reaches_the_team_and_reply_comes_back(self):
        resp = self._send()
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertEqual(len(mail.outbox), 1)
        page = f"/admin/accounts/contactmessage/{resp.data['id']}/change/"
        self.assertEqual(admin_browser().post(page, {"reply": "C'est réparé."}).status_code, 302)
        row = self.api.get("/api/auth/contact/").data[0]
        self.assertEqual(row["reply"], "C'est réparé.")
        self.assertIsNotNone(row["replied_at"])
        note = self.api.get("/api/notifications/").data["results"][0]
        self.assertEqual((note["type"], note["title"], note["body"]),
                         ("contact_reply", "رد من BRICOOL", "C'est réparé."))

    def test_empty_and_too_many_messages(self):
        self.assertEqual(self._send(body="  ").status_code, 400)
        for _ in range(ContactMessage.MAX_OPEN):
            self.assertEqual(self._send().status_code, 201)
        self.assertEqual(self._send().status_code, 400)

    def test_private_and_erased_with_the_account(self):
        self._send()
        other = APIClient()
        other.force_authenticate(User.objects.create_user(phone="+213661000212"))
        self.assertEqual(other.get("/api/auth/contact/").data, [])
        self.assertEqual(APIClient().get("/api/auth/contact/").status_code, 401)
        privacy.anonymize_user(self.user)
        self.assertFalse(ContactMessage.objects.exists())


class FavoriteTests(TestCase):
    def setUp(self):
        self.pro = make_pro("+213661000221", status="approved")
        self.user = User.objects.create_user(phone="+213661000222")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def _add(self, value):
        return self.api.post("/api/favorites/", {"provider": value}, format="json").status_code

    def test_add_list_remove(self):
        self.assertEqual(self._add(self.pro.pk), 201)
        self.assertEqual(self._add(self.pro.pk), 201)  # deux fois : pas de doublon
        rows = self.api.get("/api/favorites/").data
        self.assertEqual([r["id"] for r in rows], [self.pro.pk])
        self.assertNotIn("+213661000221", str(rows))
        self.assertTrue(self.api.get(f"/api/providers/{self.pro.pk}/").data["is_favorite"])
        self.assertFalse(APIClient().get(f"/api/providers/{self.pro.pk}/").data["is_favorite"])
        self.api.delete(f"/api/favorites/{self.pro.pk}/")
        self.assertEqual(self.api.get("/api/favorites/").data, [])

    def test_refuses_unknown_pending_or_self(self):
        for value in (make_pro("+213661000223").pk, 99999, "abc", None):
            self.assertEqual(self._add(value), 400)
        self.api.force_authenticate(self.pro.user)
        self.assertEqual(self._add(self.pro.pk), 400)

    def test_erased_with_the_artisan_account(self):
        FavoriteProvider.objects.create(user=self.user, provider=self.pro)
        self.assertEqual(len(privacy.export_user_data(self.user)["artisans_favoris"]), 1)
        privacy.anonymize_user(self.pro.user)
        self.assertFalse(FavoriteProvider.objects.exists())


class SmsLimitTests(TestCase):
    """Limite par numéro : un même numéro attend, les autres (même connexion 4G) continuent."""

    def _ask(self, phone):
        return APIClient().post("/api/auth/otp/request/", {"phone": phone, "purpose": "registration"}, format="json")

    @override_settings(OTP_PER_PHONE_HOUR=2)
    def test_limit_is_per_phone_and_gives_the_waiting_time(self):
        cache.clear()
        for _ in range(2):
            self.assertEqual(self._ask("+213661000251").status_code, 200)
        refused = self._ask("+213661000251")
        self.assertEqual(refused.status_code, 429)
        self.assertTrue(3500 < int(refused["Retry-After"]) <= 3600, refused["Retry-After"])
        self.assertEqual(self._ask("+213661000252").status_code, 200)
        PhoneOTP.objects.update(created_at=timezone.now() - timedelta(minutes=61))
        self.assertEqual(self._ask("+213661000251").status_code, 200)


class NameTests(TestCase):
    def test_client_changes_name_but_verified_artisan_cannot(self):
        api = APIClient()
        api.force_authenticate(User.objects.create_user(phone="+213661000231", full_name="Ancien"))
        resp = api.patch("/api/auth/me/", {"full_name": " Nouveau   Nom "}, format="json")
        self.assertEqual(resp.data["full_name"], "Nouveau Nom")
        self.assertEqual(api.patch("/api/auth/me/", {"full_name": " "}, format="json").status_code, 400)

        api.force_authenticate(make_pro("+213661000232", status="approved", name="Vrai Nom").user)
        self.assertEqual(api.patch("/api/auth/me/", {"full_name": "Autre Nom"}, format="json").status_code, 400)
        same = api.patch("/api/auth/me/", {"full_name": "Vrai Nom", "language": "en"}, format="json")
        self.assertEqual(same.status_code, 200)


class NotificationListTests(TestCase):
    def test_titles_follow_the_language_and_show_the_request(self):
        wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        user = User.objects.create_user(phone="+213661000241", language="fr")
        req = ServiceRequest.objects.create(
            client=user, category=Category.objects.create(name_fr="Plomberie", order=1), title="Fuite cuisine",
            description="x", wilaya=wilaya, commune=Commune.objects.create(wilaya=wilaya, name_fr="Kouba"),
            urgency="today",
        )
        notify(user, "quote_received", "Nouveau devis reçu", "Karim a répondu.", data={"request_id": req.id})
        api = APIClient()
        api.force_authenticate(user)
        row = api.get("/api/notifications/").data["results"][0]
        self.assertEqual((row["title"], row["body"]), ("Nouveau devis reçu", "Karim a répondu."))
        user.language = "en"
        user.save()
        row = api.get("/api/notifications/").data["results"][0]
        self.assertEqual((row["title"], row["body"]), ("New quote received", "Fuite cuisine"))

        # lire la conversation marque aussi ses notifications « Nouveau message » comme lues
        pro = make_pro("+213661000242", status="approved").user
        conv = Conversation.objects.create(request=req, client=user, provider=pro)
        other = APIClient()
        other.force_authenticate(pro)
        self.assertEqual(
            other.post(f"/api/conversations/{conv.id}/messages/", {"body": "Bonjour"}, format="json").status_code, 201)
        self.assertEqual(api.get("/api/notifications/unread_count/").data["unread"], 2)
        api.get(f"/api/conversations/{conv.id}/messages/")
        self.assertEqual(api.get("/api/notifications/unread_count/").data["unread"], 1)
        self.assertIsNone(api.get("/api/conversations/").data["results"][0]["other_party"]["photo"])
