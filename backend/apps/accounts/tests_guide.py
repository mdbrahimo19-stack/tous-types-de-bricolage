"""Vidéos « Comment ça marche ? » montrées dans l'app (une par espace et par langue)."""
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import GuideVideo

TMP_MEDIA = tempfile.mkdtemp(prefix="bricool-test-media-")
URL = "/api/auth/guide-videos/"


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class GuideVideoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.api = APIClient()  # sans compte : la vidéo se regarde avant l'inscription

    def _video(self, audience, language, **extra):
        return GuideVideo.objects.create(
            audience=audience, language=language, title=f"{audience}-{language}",
            file=SimpleUploadedFile(f"{audience}-{language}.mp4", b"\x00\x00\x00\x18ftypmp42", content_type="video/mp4"),
            **extra,
        )

    def test_right_space_and_language(self):
        self._video("client", "fr")
        self._video("client", "ar")
        self._video("pro", "fr")
        resp = self.api.get(URL, {"audience": "client", "language": "ar"})
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual((resp.data["audience"], resp.data["language"]), ("client", "ar"))
        self.assertTrue(resp.data["url"].startswith("http://testserver/media/guide_videos/"))
        self.assertEqual(self.api.get(URL, {"audience": "pro", "language": "fr"}).data["title"], "pro-fr")

    def test_falls_back_to_french(self):
        self._video("pro", "fr")
        resp = self.api.get(URL, {"audience": "pro", "language": "en"})
        self.assertEqual(resp.data["language"], "fr")

    def test_hidden_video_and_no_video(self):
        self._video("client", "fr", is_active=False)
        self.assertEqual(self.api.get(URL, {"audience": "client", "language": "fr"}).status_code, 404)
        self.assertEqual(self.api.get(URL, {"audience": "pirate"}).status_code, 400)
