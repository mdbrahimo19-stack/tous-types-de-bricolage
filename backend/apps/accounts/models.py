import os
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils import timezone
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _
from phonenumber_field.modelfields import PhoneNumberField


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, phone, password=None, **extra):
        if not phone:
            raise ValueError(_("Le numéro de téléphone est obligatoire."))
        user = self.model(phone=phone, **extra)
        user.set_password(password)  # password=None -> mot de passe inutilisable
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        extra.setdefault("phone_verified", True)
        if extra.get("is_staff") is not True or extra.get("is_superuser") is not True:
            raise ValueError(_("Un superuser doit avoir is_staff=True et is_superuser=True."))
        return self.create_user(phone, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    class Language(models.TextChoices):
        FR = "fr", _("Français")
        AR = "ar", _("العربية")
        EN = "en", _("English")

    phone = PhoneNumberField(_("téléphone"), unique=True)
    email = models.EmailField(_("email"), blank=True)
    full_name = models.CharField(_("nom complet"), max_length=150, blank=True)
    photo = models.ImageField(_("photo"), upload_to="users/", blank=True, null=True)

    is_client = models.BooleanField(_("est client"), default=True)
    is_provider = models.BooleanField(_("est prestataire"), default=False)
    phone_verified = models.BooleanField(_("téléphone vérifié"), default=False)
    language = models.CharField(_("langue"), max_length=2, choices=Language.choices, default=Language.FR)

    is_active = models.BooleanField(_("actif"), default=True)
    is_staff = models.BooleanField(_("accès admin"), default=False)
    date_joined = models.DateTimeField(_("date d'inscription"), default=timezone.now)
    last_seen_at = models.DateTimeField(_("dernière activité"), null=True, blank=True)

    # preuve du consentement (loi 18-07) : version de la politique acceptée et date
    privacy_version = models.CharField(_("politique de confidentialité acceptée"), max_length=20, blank=True)
    privacy_accepted_at = models.DateTimeField(_("acceptée le"), null=True, blank=True)

    # preuve d'acceptation des conditions d'utilisation pour les professionnels : version et date
    pro_terms_version = models.CharField(_("conditions professionnels acceptées"), max_length=20, blank=True)
    pro_terms_accepted_at = models.DateTimeField(_("conditions acceptées le"), null=True, blank=True)

    # preuve d'acceptation des conditions d'utilisation pour les clients : version et date
    client_terms_version = models.CharField(_("conditions clients acceptées"), max_length=20, blank=True)
    client_terms_accepted_at = models.DateTimeField(_("conditions clients acceptées le"), null=True, blank=True)

    def accept_client_terms(self, version, save=True):
        self.client_terms_version = version
        self.client_terms_accepted_at = timezone.now()
        if save:
            self.save(update_fields=["client_terms_version", "client_terms_accepted_at"])

    @property
    def client_terms_required(self):
        """Vrai tant que la version actuelle des conditions clients n'est pas acceptée (publier une demande)."""
        from django.conf import settings

        return self.client_terms_version != settings.CLIENT_TERMS_VERSION

    def accept_privacy(self, version, save=True):
        self.privacy_version = version
        self.privacy_accepted_at = timezone.now()
        if save:
            self.save(update_fields=["privacy_version", "privacy_accepted_at"])

    def accept_pro_terms(self, version, save=True):
        self.pro_terms_version = version
        self.pro_terms_accepted_at = timezone.now()
        if save:
            self.save(update_fields=["pro_terms_version", "pro_terms_accepted_at"])

    @property
    def pro_terms_required(self):
        """Vrai pour un professionnel qui n'a pas accepté la version actuelle des conditions."""
        from django.conf import settings

        return self.is_provider and self.pro_terms_version != settings.PRO_TERMS_VERSION

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _("utilisateur")
        verbose_name_plural = _("utilisateurs")
        ordering = ("-date_joined",)

    def __str__(self):
        return self.full_name or str(self.phone)


class ClientProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="client_profile")
    reliability_score = models.DecimalField(_("score de fiabilité"), max_digits=3, decimal_places=1, default=5)
    # commune choisie à l'inscription (pas de position GPS précise conservée pour le client)
    commune = models.ForeignKey(
        "locations.Commune", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("profil client")
        verbose_name_plural = _("profils clients")

    def __str__(self):
        return f"Client · {self.user}"


class ProviderProfile(models.Model):
    class LegalStatus(models.TextChoices):
        AUTO = "auto_entrepreneur", _("Auto-entrepreneur")
        ARTISAN = "artisan", _("Artisan inscrit")
        COMPANY = "entreprise", _("Entreprise")
        UNDECLARED = "non_declare", _("Non déclaré")

    class Verification(models.TextChoices):
        PENDING = "pending", _("En attente")
        APPROVED = "approved", _("Validé")
        REJECTED = "rejected", _("Refusé")

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="provider_profile")
    business_name = models.CharField(_("raison sociale"), max_length=150, blank=True)
    legal_status = models.CharField(_("statut juridique"), max_length=20, choices=LegalStatus.choices, default=LegalStatus.UNDECLARED)
    rc_number = models.CharField(_("n° registre de commerce"), max_length=50, blank=True)
    nif = models.CharField("NIF", max_length=50, blank=True)
    bio = models.TextField(_("description"), blank=True)
    years_experience = models.PositiveSmallIntegerField(_("années d'expérience"), default=0)

    base_wilaya = models.ForeignKey(
        "locations.Wilaya", null=True, blank=True, on_delete=models.SET_NULL, related_name="based_providers"
    )
    service_communes = models.ManyToManyField("locations.Commune", blank=True, related_name="providers")
    radius_km = models.PositiveSmallIntegerField(_("rayon de déplacement (km)"), default=10)
    latitude = models.DecimalField(_("latitude (base)"), max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(_("longitude (base)"), max_digits=9, decimal_places=6, null=True, blank=True)

    verification_status = models.CharField(
        _("statut de vérification"), max_length=10, choices=Verification.choices, default=Verification.PENDING
    )
    verification_notes = models.TextField(_("notes de vérification (interne)"), blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    rating_avg = models.DecimalField(_("note moyenne"), max_digits=3, decimal_places=2, default=0)
    reviews_count = models.PositiveIntegerField(default=0)
    missions_count = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(_("disponible"), default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("profil prestataire")
        verbose_name_plural = _("profils prestataires")

    def __str__(self):
        return f"Prestataire · {self.business_name or self.user}"

    @property
    def is_verified(self):
        return self.verification_status == self.Verification.APPROVED


class PortfolioPhoto(models.Model):
    """Photo d'un travail réalisé par l'artisan (galerie visible sur sa fiche publique)."""

    MAX_PER_PROVIDER = 12

    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE, related_name="portfolio")
    image = models.ImageField(_("photo"), upload_to="portfolio/%Y/%m/")
    caption = models.CharField(_("légende"), max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("réalisation")
        verbose_name_plural = _("réalisations")
        ordering = ("-created_at",)

    def __str__(self):
        return self.caption or f"Réalisation #{self.pk}"


@deconstructible
class PrivateStorage(FileSystemStorage):
    """Dossier privé (PRIVATE_MEDIA_ROOT), hors de MEDIA_ROOT : ces fichiers n'ont aucun lien public."""

    @property
    def base_location(self):
        return settings.PRIVATE_MEDIA_ROOT

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("Fichier privé : pas de lien public.")


@deconstructible
class RandomName:
    """Range le fichier sous un nom tiré au hasard : ni le nom d'origine, ni un nom qu'on puisse deviner."""

    def __init__(self, prefix):
        self.prefix = prefix

    def __call__(self, instance, filename):
        ext = os.path.splitext(filename)[1].lower()
        ext = ext if ext in {".jpg", ".jpeg", ".png", ".webp"} else ".jpg"
        return f"{timezone.now():{self.prefix}}{uuid.uuid4().hex}{ext}"


def document_path(instance, filename):
    # nom tiré au hasard : ni le nom de l'artisan ni celui du fichier d'origine
    return f"documents/{uuid.uuid4().hex}.jpg"


class ProviderDocument(models.Model):
    """Pièce envoyée par un artisan pour la vérification (voir verification.py)."""

    class Kind(models.TextChoices):
        ID_FRONT = "id_front", _("Pièce d'identité (recto)")
        ID_BACK = "id_back", _("Pièce d'identité (verso)")
        TRADE = "trade", _("Registre de commerce ou carte d'artisan")
        DIPLOMA = "diploma", _("Diplôme ou attestation")

    class Status(models.TextChoices):
        PENDING = "pending", _("À vérifier")
        APPROVED = "approved", _("Acceptée")
        REJECTED = "rejected", _("Refusée")

    MAX_DIPLOMAS = 3

    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(_("type"), max_length=10, choices=Kind.choices)
    file = models.FileField(_("image"), storage=PrivateStorage(),upload_to=document_path, blank=True)
    status = models.CharField(_("décision"), max_length=10, choices=Status.choices, default=Status.PENDING)
    reject_reason = models.CharField(_("raison du refus (vue par l'artisan)"), max_length=150, blank=True)
    created_at = models.DateTimeField(_("envoyée le"), auto_now_add=True)
    reviewed_at = models.DateTimeField(_("vérifiée le"), null=True, blank=True)

    class Meta:
        verbose_name = _("pièce à vérifier")
        verbose_name_plural = _("pièces à vérifier")
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.get_kind_display()} · {self.provider.user}"


class ContactMessage(models.Model):
    """Message envoyé à l'équipe depuis « Nous contacter » ; la réponse est lue dans l'application."""

    class Topic(models.TextChoices):
        ACCOUNT = "account", _("Mon compte")
        MISSION = "mission", _("Une mission")
        PAYMENT = "payment", _("Points et paiement")
        BUG = "bug", _("Problème dans l'application")
        OTHER = "other", _("Autre")

    MAX_OPEN = 5

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="contact_messages")
    topic = models.CharField(_("sujet"), max_length=10, choices=Topic.choices, default=Topic.OTHER)
    body = models.TextField(_("message"), max_length=1000)
    reply = models.TextField(_("réponse (vue par la personne)"), max_length=1000, blank=True)
    replied_at = models.DateTimeField(_("répondu le"), null=True, blank=True)
    created_at = models.DateTimeField(_("reçu le"), auto_now_add=True)

    class Meta:
        verbose_name = _("message de contact")
        verbose_name_plural = _("messages de contact")
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.get_topic_display()} · {self.user}"


class FavoriteProvider(models.Model):
    """Artisan gardé en favori par un client (l'artisan n'en est pas informé)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites")
    provider = models.ForeignKey(ProviderProfile, on_delete=models.CASCADE, related_name="favorited_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("artisan favori")
        verbose_name_plural = _("artisans favoris")
        ordering = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=["user", "provider"], name="uniq_artisan_favori")]

    def __str__(self):
        return f"{self.user} → {self.provider}"


class SiteText(models.Model):
    """Texte du site vitrine modifiable depuis l'administration (remplace le texte par défaut)."""

    key = models.CharField(_("texte"), max_length=40, unique=True)
    fr = models.TextField(_("français"), blank=True)
    ar = models.TextField(_("arabe"), blank=True)
    en = models.TextField(_("anglais"), blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("texte du site web")
        verbose_name_plural = _("textes du site web")
        ordering = ("key",)

    def __str__(self):
        return self.key


class GuideVideo(models.Model):
    """Vidéo « Comment ça marche ? » montrée dans l'app (espace client ou professionnel, par langue).
    Gérée dans l'administration : remplacer le fichier suffit, l'app n'a pas besoin d'être mise à jour."""

    class Audience(models.TextChoices):
        CLIENT = "client", _("Client")
        PRO = "pro", _("Professionnel")

    class Language(models.TextChoices):
        FR = "fr", _("Français")
        AR = "ar", _("العربية")
        EN = "en", _("English")

    audience = models.CharField(_("espace"), max_length=10, choices=Audience.choices)
    language = models.CharField(_("langue"), max_length=2, choices=Language.choices)
    title = models.CharField(_("titre"), max_length=120, blank=True)
    file = models.FileField(_("vidéo (MP4)"), upload_to="guide_videos/")
    duration_seconds = models.PositiveIntegerField(_("durée (secondes)"), null=True, blank=True)
    is_active = models.BooleanField(_("visible dans l'app"), default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("vidéo explicative")
        verbose_name_plural = _("vidéos explicatives")
        ordering = ("audience", "language")
        constraints = [
            models.UniqueConstraint(fields=["audience", "language"], name="one_guide_video_per_audience_language"),
        ]

    def __str__(self):
        return f"{self.get_audience_display()} · {self.get_language_display()}"


class DailyVisit(models.Model):
    """Une ligne par personne, par jour et par application : statistiques de fréquentation.

    Donnée minimale (pas d'heure précise, pas de position) ; effacée après 13 mois."""

    class App(models.TextChoices):
        CLIENT = "client", _("BRICOOL (client)")
        PRO = "pro", _("BRICOOL Pro (artisan)")
        OTHER = "", _("Autre / ancienne version")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="visits")
    day = models.DateField(_("jour"), db_index=True)
    app = models.CharField(_("application"), max_length=8, choices=App.choices, blank=True, default="")
    hits = models.PositiveIntegerField(_("requêtes"), default=1)

    class Meta:
        verbose_name = _("visite")
        verbose_name_plural = _("visites")
        ordering = ("-day",)
        constraints = [models.UniqueConstraint(fields=["user", "day", "app"], name="uniq_visite_par_jour")]

    def __str__(self):
        return f"{self.user} · {self.day} · {self.app or 'autre'}"


class PhoneOTP(models.Model):
    class Purpose(models.TextChoices):
        REGISTRATION = "registration", _("Inscription")
        LOGIN = "login", _("Connexion")
        RESET = "password_reset", _("Réinitialisation")

    phone = PhoneNumberField(_("téléphone"))
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=20, choices=Purpose.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = _("code OTP")
        verbose_name_plural = _("codes OTP")
        indexes = [models.Index(fields=["phone", "purpose", "-created_at"])]

    def __str__(self):
        return f"OTP {self.phone} ({self.purpose})"

    @property
    def is_valid(self):
        return (
            self.consumed_at is None
            and self.attempts < settings.OTP_MAX_ATTEMPTS
            and timezone.now() < self.expires_at
        )

    @classmethod
    def default_expiry(cls):
        return timezone.now() + timedelta(seconds=settings.OTP_TTL_SECONDS)


class AdminLoginFailure(models.Model):
    """Essai de connexion raté à l'admin : sert à bloquer ceux qui devinent les mots de passe (dashboard/site.py)."""

    username = models.CharField(max_length=64, db_index=True)
    ip = models.CharField(max_length=45, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class InboundVerification(models.Model):
    """Vérification par « SMS inversé » : l'utilisateur envoie le code (voir inbound.py)."""

    phone = PhoneNumberField(_("téléphone"))
    purpose = models.CharField(max_length=20, choices=PhoneOTP.Purpose.choices)
    code = models.CharField(max_length=6)  # affiché à l'utilisateur : inutile sans son téléphone
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(_("demandée le"), auto_now_add=True)
    expires_at = models.DateTimeField(_("expire le"))
    verified_at = models.DateTimeField(_("SMS reçu le"), null=True, blank=True)
    consumed_at = models.DateTimeField(_("utilisée le"), null=True, blank=True)

    class Meta:
        verbose_name = _("vérification par SMS reçu")
        verbose_name_plural = _("vérifications par SMS reçu")
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["phone", "code"], name="sms_recu_idx")]

    def __str__(self):
        return f"SMS reçu {self.phone} ({self.purpose})"


class DeviceToken(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="devices")
    token = models.CharField(max_length=255, unique=True)
    platform = models.CharField(max_length=20, default="android")
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("jeton d'appareil (push)")
        verbose_name_plural = _("jetons d'appareils (push)")

    def __str__(self):
        return f"{self.user} · {self.platform}"
