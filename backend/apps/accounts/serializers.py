from decimal import Decimal

from django.db import transaction
from phonenumber_field.serializerfields import PhoneNumberField
from rest_framework import serializers

from apps.locations.models import Commune

from .models import ClientProfile, ContactMessage, ProviderDocument, ProviderProfile, User

PURPOSES = ["registration", "login", "password_reset"]


class OTPRequestSerializer(serializers.Serializer):
    phone = PhoneNumberField(region="DZ")
    purpose = serializers.ChoiceField(choices=PURPOSES, default="registration")


class OTPVerifySerializer(serializers.Serializer):
    phone = PhoneNumberField(region="DZ")
    code = serializers.CharField(min_length=4, max_length=8, trim_whitespace=True)
    purpose = serializers.ChoiceField(choices=PURPOSES, default="registration")
    full_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    as_provider = serializers.BooleanField(required=False, default=False)
    language = serializers.ChoiceField(choices=["fr", "ar", "en"], required=False, default="fr")
    # consentement explicite à la politique de confidentialité (obligatoire à l'inscription)
    accept_privacy = serializers.BooleanField(required=False, default=False)
    # conditions d'utilisation pour les clients (case séparée ; obligatoires pour publier une demande)
    accept_client_terms = serializers.BooleanField(required=False, default=False)
    # commune choisie à l'inscription (bouton GPS ou recherche) ; position GPS gardée pour un pro seulement
    commune = serializers.PrimaryKeyRelatedField(
        queryset=Commune.objects.filter(wilaya__is_active=True), required=False, allow_null=True
    )
    latitude = serializers.FloatField(required=False, allow_null=True, min_value=-90, max_value=90)
    longitude = serializers.FloatField(required=False, allow_null=True, min_value=-180, max_value=180)


class InboundVerifySerializer(OTPVerifySerializer):
    """SMS inversé : mêmes données d'inscription, mais numéro et objet viennent de la vérification."""

    phone = None
    code = None
    purpose = None
    token = serializers.CharField(max_length=100)


class ProviderProfileSerializer(serializers.ModelSerializer):
    is_verified = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProviderProfile
        fields = (
            "business_name", "legal_status", "rc_number", "nif", "bio", "years_experience",
            "base_wilaya", "service_communes", "radius_km", "verification_status", "is_verified",
            "rating_avg", "reviews_count", "missions_count", "is_available",
        )
        read_only_fields = ("verification_status", "is_verified", "rating_avg", "reviews_count", "missions_count")


class ClientProfileSerializer(serializers.ModelSerializer):
    commune_name = serializers.CharField(source="commune.name_fr", read_only=True, default=None)

    class Meta:
        model = ClientProfile
        fields = ("reliability_score", "commune", "commune_name")
        read_only_fields = fields


class UserSerializer(serializers.ModelSerializer):
    client_profile = ClientProfileSerializer(read_only=True)
    provider_profile = ProviderProfileSerializer(read_only=True)
    # vrai tant que l'utilisateur n'a pas accepté la version actuelle de la politique
    privacy_required = serializers.SerializerMethodField()
    # vrai pour un professionnel tant qu'il n'a pas accepté la version actuelle des conditions pro
    pro_terms_required = serializers.BooleanField(read_only=True)
    client_terms_required = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id", "phone", "email", "full_name", "photo", "is_client", "is_provider",
            "phone_verified", "language", "date_joined", "client_profile", "provider_profile",
            "privacy_version", "privacy_accepted_at", "privacy_required",
            "pro_terms_version", "pro_terms_accepted_at", "pro_terms_required",
            "client_terms_version", "client_terms_accepted_at", "client_terms_required",
        )
        read_only_fields = ("id", "phone", "is_client", "is_provider", "phone_verified", "date_joined",
                            "privacy_version", "privacy_accepted_at", "pro_terms_version", "pro_terms_accepted_at",
                            "client_terms_version", "client_terms_accepted_at")

    def get_privacy_required(self, obj):
        from django.conf import settings

        return obj.privacy_version != settings.PRIVACY_POLICY_VERSION

    def validate_full_name(self, value):
        value = " ".join(value.split())
        user = self.instance
        if user is None or value == user.full_name:
            return value
        if len(value) < 2:
            raise serializers.ValidationError("Écrivez votre nom.")
        profile = getattr(user, "provider_profile", None)
        # l'équipe a vérifié ce nom : il ne change plus sans elle
        if profile is not None and profile.is_verified:
            raise serializers.ValidationError("Votre nom a été vérifié : contactez-nous pour le changer.")
        return value


class ProviderDocumentSerializer(serializers.ModelSerializer):
    """État d'une pièce, sans lien vers l'image."""

    class Meta:
        model = ProviderDocument
        fields = ("id", "kind", "status", "reject_reason", "created_at", "reviewed_at")
        read_only_fields = fields


class ProviderDocumentInSerializer(serializers.Serializer):
    MAX_BYTES = 8 * 1024 * 1024

    kind = serializers.ChoiceField(choices=ProviderDocument.Kind.choices)
    file = serializers.ImageField()

    def validate_file(self, f):
        if f.size > self.MAX_BYTES:
            raise serializers.ValidationError("Photo trop lourde (8 Mo maximum).")
        return f


class ContactMessageSerializer(serializers.ModelSerializer):
    body = serializers.CharField(min_length=5, max_length=1000)

    class Meta:
        model = ContactMessage
        fields = ("id", "topic", "body", "reply", "replied_at", "created_at")
        read_only_fields = ("id", "reply", "replied_at", "created_at")


@transaction.atomic
def get_or_create_user_after_otp(phone, *, full_name="", as_provider=False, language="fr") -> tuple[User, bool]:
    user, created = User.objects.get_or_create(
        phone=phone,
        defaults={"full_name": full_name, "language": language, "phone_verified": True},
    )
    changed = []
    if not user.phone_verified:
        user.phone_verified = True
        changed.append("phone_verified")
    if full_name and not user.full_name:
        user.full_name = full_name
        changed.append("full_name")
    if as_provider and not user.is_provider:
        user.is_provider = True
        changed.append("is_provider")
    if changed:
        user.save(update_fields=changed)

    ClientProfile.objects.get_or_create(user=user)
    if user.is_provider:
        ProviderProfile.objects.get_or_create(user=user)
    return user, created


@transaction.atomic
def apply_signup_commune(user, commune, latitude=None, longitude=None):
    """Range la commune choisie à l'inscription, sans jamais écraser un réglage existant.

    Client : commune du profil. Pro : wilaya de base, 1re commune de travail et point GPS
    (sa position si donnée, sinon le centre de la commune) pour recevoir les demandes proches."""
    if commune is None:
        return
    client = ClientProfile.objects.get_or_create(user=user)[0]
    if client.commune_id is None:
        client.commune = commune
        client.save(update_fields=["commune"])
    if not user.is_provider:
        return
    pro = ProviderProfile.objects.get_or_create(user=user)[0]
    changed = []
    if pro.base_wilaya_id is None:
        pro.base_wilaya_id = commune.wilaya_id
        changed.append("base_wilaya")
    if pro.latitude is None or pro.longitude is None:
        lat, lng = (latitude, longitude) if latitude is not None and longitude is not None \
            else (commune.latitude, commune.longitude)
        if lat is not None and lng is not None:
            pro.latitude = Decimal(str(lat)).quantize(Decimal("0.000001"))
            pro.longitude = Decimal(str(lng)).quantize(Decimal("0.000001"))
            changed += ["latitude", "longitude"]
    if changed:
        pro.save(update_fields=changed)
    if not pro.service_communes.exists():
        pro.service_communes.add(commune)
