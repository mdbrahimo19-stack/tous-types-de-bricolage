"""Protections : captures de paiement et photos privées, essais de connexion à l'admin, clé secrète."""
import os
import subprocess
import sys
from io import BytesIO
from unittest import mock

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient

from apps.accounts.models import AdminLoginFailure, User
from apps.billing.models import Payment
from apps.billing.services import account_for
from apps.catalog.models import Category
from apps.locations.models import Commune, Wilaya
from apps.marketplace.models import Conversation, Message, ServiceRequest
from apps.marketplace.tests import make_provider, make_user


def photo_with_gps():
    img = Image.new("RGB", (30, 30), (200, 20, 20))
    exif = Image.Exif()
    exif.get_ifd(0x8825)[1] = "N"
    buf = BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    return SimpleUploadedFile("ma-photo.jpg", buf.getvalue(), content_type="image/jpeg")


class PrivateFilesTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(phone="+213550000001", password="Un-Vrai-Mot2Passe")
        self.wilaya = Wilaya.objects.create(code="16", name_fr="Alger", is_active=True)
        self.commune = Commune.objects.create(wilaya=self.wilaya, name_fr="Kouba")
        self.category = Category.objects.create(name_fr="Plomberie", order=1)

    def test_payment_capture_only_for_admin(self):
        user, profile = make_provider("+213550000002", self.category, [self.commune])
        account = account_for(profile)
        payment = Payment.objects.create(account=account, points=25, amount_da=250)
        payment.screenshot.save("mon-nom.png", ContentFile(b"image"))
        name = payment.screenshot.name
        self.assertNotIn("mon-nom", name)
        self.assertTrue(payment.screenshot.path.startswith(os.path.abspath(settings.PRIVATE_MEDIA_ROOT)))
        self.assertEqual(self.client.get(f"/media/{name}").status_code, 404)
        url = f"/admin/billing/payment/{payment.pk}/capture/"
        self.assertEqual(self.client.get(url).status_code, 302)  # non connecté : page de connexion
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 302)  # l'artisan non plus
        self.client.force_login(self.admin)
        self.assertEqual(b"".join(self.client.get(url).streaming_content), b"image")
        for page in ("/admin/billing/payment/", f"/admin/billing/payment/{payment.pk}/change/"):
            self.assertContains(self.client.get(page), url)

    def test_message_photo_signed_link(self):
        client = make_user("+213550000003")
        pro, _ = make_provider("+213550000004", self.category, [self.commune])
        req = ServiceRequest.objects.create(
            client=client, category=self.category, title="Fuite", description="Eau",
            wilaya=self.wilaya, commune=self.commune,
        )
        conv = Conversation.objects.create(request=req, client=client, provider=pro)
        api = APIClient()
        api.force_authenticate(client)
        r = api.post(
            f"/api/conversations/{conv.pk}/messages/", {"type": "photo", "attachment": photo_with_gps()},
            format="multipart",
        )
        self.assertEqual(r.status_code, 201, r.content)
        link = r.data["attachment"]
        self.assertTrue(link.startswith("http://testserver/api/message-photo/"))
        got = self.client.get(link)
        self.assertEqual(got.status_code, 200)
        with Image.open(BytesIO(b"".join(got.streaming_content))) as img:
            self.assertEqual(len(img.getexif()), 0)  # position GPS retirée
        self.assertEqual(self.client.get(f"/media/{Message.objects.get().attachment.name}").status_code, 404)
        self.assertEqual(self.client.get(link[:-3] + "xx/").status_code, 404)  # lien modifié
        with mock.patch("apps.marketplace.files.timezone.now", return_value=timezone.now() + timezone.timedelta(days=3)):
            self.assertEqual(self.client.get(link).status_code, 404)  # lien périmé
        stranger = APIClient()
        stranger.force_authenticate(make_user("+213550000005"))
        self.assertEqual(stranger.get(f"/api/conversations/{conv.pk}/messages/").status_code, 404)
        self.client.force_login(self.admin)
        page = self.client.get(f"/admin/marketplace/message/{Message.objects.get().pk}/change/")
        self.assertContains(page, "Ouvrir la photo")


class AdminLoginLimitTests(TestCase):
    PASSWORD = "Un-Vrai-Mot2Passe"

    def setUp(self):
        User.objects.create_superuser(phone="+213550000001", password=self.PASSWORD)

    def login(self, password, username="+213550000001", ip="10.0.0.1"):
        return self.client.post(
            "/admin/login/", {"username": username, "password": password, "next": "/admin/"}, REMOTE_ADDR=ip
        )

    def test_blocked_after_five_failures_even_with_good_password(self):
        for _ in range(5):
            self.assertEqual(self.login("faux").status_code, 200)
        self.assertEqual(self.login(self.PASSWORD).status_code, 429)
        self.assertEqual(self.login(self.PASSWORD, username="0550000001").status_code, 429)  # même numéro écrit autrement
        self.assertEqual(self.login(self.PASSWORD, ip="10.0.0.2").status_code, 302)  # l'équipe garde l'accès ailleurs

    def test_success_resets_and_block_expires(self):
        for _ in range(4):
            self.login("faux")
        self.assertEqual(self.login(self.PASSWORD).status_code, 302)
        self.assertEqual(AdminLoginFailure.objects.count(), 0)
        self.client.logout()
        for _ in range(5):
            self.login("faux")
        AdminLoginFailure.objects.update(created_at=timezone.now() - timezone.timedelta(minutes=16))
        self.assertEqual(self.login(self.PASSWORD).status_code, 302)

    def test_one_connection_trying_many_accounts(self):
        for i in range(20):
            self.login("faux", username=f"+2135511111{i:02d}")
        self.assertEqual(self.login("faux", username="+213559999999").status_code, 429)


class SecretKeyTests(SimpleTestCase):
    def start(self, key):
        env = {**os.environ, "DJANGO_DEBUG": "False", "DJANGO_SECRET_KEY": key}
        return subprocess.run(
            [sys.executable, "-c", "import config.settings"], cwd=settings.BASE_DIR, env=env, capture_output=True
        )

    def test_real_server_refuses_the_public_or_short_key(self):
        for key in ("dev-insecure-change-me-0000000000000000000000000000000000000000", "courte"):
            self.assertIn(b"DJANGO_SECRET_KEY", self.start(key).stderr)
        self.assertEqual(self.start("x7" * 25).returncode, 0)
