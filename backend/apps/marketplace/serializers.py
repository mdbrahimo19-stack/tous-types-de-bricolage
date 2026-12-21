from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.accounts.verification import clean_image
from apps.accounts.models import PortfolioPhoto, ProviderProfile
from apps.catalog.models import Category, ProviderCategory
from apps.catalog.serializers import CategoryBriefSerializer
from apps.locations.geo import haversine_km
from apps.locations.models import Commune, Wilaya

from . import attendance
from .files import message_photo_path
from .models import (
    Conversation,
    Message,
    Mission,
    MissionPhoto,
    Notification,
    Quote,
    RequestPhoto,
    Review,
    ServiceRequest,
)
from .push_texts import push_text


class RequestPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = RequestPhoto
        fields = ("id", "image", "order", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_image(self, f):
        return clean_image(f)  # retire la position GPS cachée dans la photo


class ServiceRequestSerializer(serializers.ModelSerializer):
    category_detail = CategoryBriefSerializer(source="category", read_only=True)
    photos = RequestPhotoSerializer(many=True, read_only=True)
    client_name = serializers.CharField(source="client.full_name", read_only=True)
    quotes_count = serializers.IntegerField(read_only=True, default=0)
    # nombre de bricoleurs proches à qui la demande a été envoyée
    dispatched_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = ServiceRequest
        fields = (
            "id", "client_name", "category", "category_detail", "title", "description",
            "address", "wilaya", "commune", "latitude", "longitude",
            "urgency", "budget_min", "budget_max",
            "status", "published_at", "expires_at", "created_at", "updated_at",
            "photos", "quotes_count", "dispatched_count",
        )
        read_only_fields = (
            "status", "published_at", "expires_at", "created_at", "updated_at",
            "wilaya", "commune", "latitude", "longitude",
        )

    def validate_address(self, address):
        if address is not None and address.user_id != self.context["request"].user.id:
            raise serializers.ValidationError("Adresse inconnue.")
        return address

    def validate(self, attrs):
        address = attrs.get("address") or getattr(self.instance, "address", None)
        init = self.initial_data

        if address is not None:
            attrs["_loc"] = {
                "wilaya": address.wilaya, "commune": address.commune,
                "latitude": address.latitude, "longitude": address.longitude,
            }
        elif not self.instance:
            wilaya = _get_or_400(Wilaya, init.get("wilaya"))
            commune = _get_or_400(Commune, init.get("commune"))
            if wilaya is None or commune is None:
                raise serializers.ValidationError("Fournir `address`, ou `wilaya` + `commune`.")
            if commune.wilaya_id != wilaya.id:
                raise serializers.ValidationError({"commune": "Commune hors de la wilaya."})
            attrs["_loc"] = {"wilaya": wilaya, "commune": commune, "latitude": None, "longitude": None}

        # position GPS du téléphone : prioritaire (c'est elle qui sert à trouver les plus proches)
        lat = _coord(init.get("latitude"), 90, "latitude")
        lng = _coord(init.get("longitude"), 180, "longitude")
        if (lat is None) != (lng is None):
            raise serializers.ValidationError("Fournir `latitude` et `longitude` ensemble.")
        if lat is not None:
            attrs.setdefault("_loc", {}).update(latitude=lat, longitude=lng)

        bmin, bmax = attrs.get("budget_min"), attrs.get("budget_max")
        if bmin is not None and bmax is not None and bmin > bmax:
            raise serializers.ValidationError({"budget_max": "Le budget max doit être ≥ au budget min."})
        return attrs

    def create(self, validated_data):
        loc = validated_data.pop("_loc", {})
        validated_data["client"] = self.context["request"].user
        validated_data.update(loc)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        loc = validated_data.pop("_loc", {})
        for field, value in loc.items():
            setattr(instance, field, value)
        return super().update(instance, validated_data)


def _coord(value, limit, name):
    """Coordonnée GPS facultative, arrondie à 6 décimales (~10 cm)."""
    if value in (None, ""):
        return None
    try:
        v = round(float(value), 6)
    except (TypeError, ValueError):
        raise serializers.ValidationError({name: "Coordonnée invalide."})
    if not -limit <= v <= limit:
        raise serializers.ValidationError({name: "Coordonnée hors limites."})
    return Decimal(f"{v:.6f}")


def _get_or_400(model, pk):
    if not pk:
        return None
    try:
        return model.objects.get(pk=pk)
    except (model.DoesNotExist, TypeError, ValueError):
        return None


# --------------------------------------------------------------------------
#  Prestataire : profil + catégories
# --------------------------------------------------------------------------
class ProviderCategorySerializer(serializers.ModelSerializer):
    category_detail = CategoryBriefSerializer(source="category", read_only=True)

    class Meta:
        model = ProviderCategory
        fields = (
            "id", "category", "category_detail",
            "years_experience", "hourly_rate", "flat_rate", "callout_fee",
        )

    def validate_category(self, category):
        if not category.is_active:
            raise serializers.ValidationError("Catégorie inactive.")
        return category


class ProviderSelfSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProviderProfile
        fields = (
            "business_name", "legal_status", "rc_number", "nif", "bio", "years_experience",
            "base_wilaya", "service_communes", "radius_km", "latitude", "longitude", "is_available",
            "verification_status", "rating_avg", "reviews_count", "missions_count",
        )
        read_only_fields = ("verification_status", "rating_avg", "reviews_count", "missions_count")
        extra_kwargs = {"radius_km": {"min_value": 1, "max_value": 100}}


class ProviderPublicSerializer(serializers.ModelSerializer):
    """Artisan tel que le client le voit sur un devis : photo et badges de confiance."""

    full_name = serializers.CharField(source="user.full_name", read_only=True)
    photo = serializers.ImageField(source="user.photo", read_only=True)
    is_verified = serializers.BooleanField(read_only=True)
    member_since = serializers.IntegerField(source="user.date_joined.year", read_only=True)

    class Meta:
        model = ProviderProfile
        fields = (
            "id", "full_name", "photo", "business_name", "legal_status",
            "years_experience", "rating_avg", "reviews_count", "missions_count", "verification_status",
            "is_verified", "member_since",
        )


# --------------------------------------------------------------------------
#  Fil des demandes (vue prestataire, coordonnées masquées — RG-04)
# --------------------------------------------------------------------------
class RequestFeedSerializer(serializers.ModelSerializer):
    category_detail = CategoryBriefSerializer(source="category", read_only=True)
    commune_name = serializers.CharField(source="commune.name_fr", read_only=True)
    wilaya_name = serializers.CharField(source="wilaya.name_fr", read_only=True)
    photos = RequestPhotoSerializer(many=True, read_only=True)
    distance_km = serializers.SerializerMethodField()
    already_quoted = serializers.SerializerMethodField()

    class Meta:
        model = ServiceRequest
        fields = (
            "id", "category", "category_detail", "title", "description",
            "wilaya_name", "commune_name", "urgency", "budget_min", "budget_max",
            "status", "published_at", "photos", "distance_km", "already_quoted",
        )

    def get_distance_km(self, obj):
        sent = getattr(obj, "my_distance", None)  # distance calculée lors de l'envoi
        if sent is not None:
            return float(sent)
        prov = self.context.get("provider")
        if not prov:
            return None
        return haversine_km(obj.latitude, obj.longitude, prov.latitude, prov.longitude)

    def get_already_quoted(self, obj):
        return obj.id in self.context.get("quoted_ids", set())


# --------------------------------------------------------------------------
#  Devis
# --------------------------------------------------------------------------
class QuoteSerializer(serializers.ModelSerializer):
    provider_detail = serializers.SerializerMethodField()
    request_title = serializers.CharField(source="request.title", read_only=True)

    class Meta:
        model = Quote
        fields = (
            "id", "request", "request_title", "provider", "provider_detail", "amount", "lead_time_days",
            "estimated_duration", "message", "status", "valid_until", "created_at",
        )
        read_only_fields = fields

    def get_provider_detail(self, obj):
        profile = getattr(obj.provider, "provider_profile", None)
        if not profile:
            return {"full_name": obj.provider.full_name}
        # le contexte (requête) donne l'adresse complète de la photo
        return ProviderPublicSerializer(profile, context=self.context).data


class QuoteCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Quote
        fields = ("amount", "lead_time_days", "estimated_duration", "message")

    def validate_amount(self, v):
        if v <= 0:
            raise serializers.ValidationError("Montant invalide.")
        return v


# --------------------------------------------------------------------------
#  Mission (coordonnées révélées après acceptation)
# --------------------------------------------------------------------------
class MissionSerializer(serializers.ModelSerializer):
    request_detail = serializers.SerializerMethodField()
    client_contact = serializers.SerializerMethodField()
    provider_contact = serializers.SerializerMethodField()
    work_open = serializers.SerializerMethodField()
    work_deadline = serializers.SerializerMethodField()

    class Meta:
        model = Mission
        fields = (
            "id", "request", "request_detail", "quote", "status", "scheduled_at",
            "confirmed_by_client", "confirmed_by_provider", "started_at", "ended_at",
            "amount_due", "payment_method", "paid_at", "payment_confirmed_by_provider",
            "client_contact", "provider_contact", "created_at",
            "arrived_at", "arrival_distance_m", "client_absent_at", "points_status", "points_deadline",
            "client_says_came", "client_answered_at", "absence_contested_at",
            "client_says_done", "work_auto_confirmed_at", "work_open", "work_deadline",
        )
        read_only_fields = fields

    def get_work_open(self, obj):
        return attendance.work_open(obj)

    def get_work_deadline(self, obj):
        return attendance.work_deadline(obj)

    def get_request_detail(self, obj):
        r = obj.request
        addr = r.address
        return {
            "title": r.title,
            "description": r.description,
            "category": r.category.name_fr,
            "urgency": r.urgency,
            "wilaya": r.wilaya.name_fr,
            "commune": r.commune.name_fr,
            "street": addr.street if addr else "",
            "quartier": addr.quartier if addr else "",
            "notes": addr.notes if addr else "",
            "latitude": r.latitude,
            "longitude": r.longitude,
            "photos": RequestPhotoSerializer(r.photos.all(), many=True).data,
        }

    def get_client_contact(self, obj):
        u = obj.request.client
        return {"full_name": u.full_name, "phone": str(u.phone)}

    def get_provider_contact(self, obj):
        u = obj.provider
        profile = getattr(u, "provider_profile", None)
        return {
            "full_name": u.full_name,
            "phone": str(u.phone),
            "business_name": profile.business_name if profile else "",
        }


# --------------------------------------------------------------------------
#  Messagerie
# --------------------------------------------------------------------------
class MessageSerializer(serializers.ModelSerializer):
    sender_role = serializers.SerializerMethodField()
    attachment = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = (
            "id", "sender", "sender_role", "type", "body", "attachment",
            "was_filtered", "read_at", "flagged", "created_at",
        )
        read_only_fields = fields

    def get_attachment(self, obj):
        if not obj.attachment:
            return None
        url, request = message_photo_path(obj), self.context.get("request")
        return request.build_absolute_uri(url) if request else url

    def get_sender_role(self, obj):
        if obj.type == Message.Type.SYSTEM:
            return "system"
        return "client" if obj.sender_id == obj.conversation.client_id else "provider"


class MessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ("type", "body", "attachment")

    def validate_attachment(self, f):
        return clean_image(f) if f else f

    def validate(self, attrs):
        mtype = attrs.get("type", Message.Type.TEXT)
        if mtype == Message.Type.TEXT and not attrs.get("body", "").strip():
            raise serializers.ValidationError({"body": "Message vide."})
        if mtype == Message.Type.PHOTO and not attrs.get("attachment"):
            raise serializers.ValidationError({"attachment": "Photo manquante."})
        return attrs


class ConversationSerializer(serializers.ModelSerializer):
    request_title = serializers.CharField(source="request.title", read_only=True)
    request_status = serializers.CharField(source="request.status", read_only=True)
    other_party = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    contacts_unlocked = serializers.BooleanField(read_only=True)

    class Meta:
        model = Conversation
        fields = (
            "id", "request", "request_title", "request_status", "other_party",
            "is_locked", "contacts_unlocked", "last_message", "last_message_at",
            "unread_count", "created_at",
        )

    def _me(self):
        return self.context["request"].user

    def get_other_party(self, obj):
        me = self._me()
        other = obj.provider if obj.client_id == me.id else obj.client
        profile = getattr(other, "provider_profile", None)
        return {
            "id": other.id,
            "full_name": other.full_name,
            "photo": self.context["request"].build_absolute_uri(other.photo.url) if other.photo else None,
            "business_name": profile.business_name if (profile and obj.provider_id == other.id) else "",
        }

    def get_last_message(self, obj):
        msg = obj.messages.order_by("-created_at").first()
        if not msg:
            return None
        return {"type": msg.type, "body": msg.body[:120], "created_at": msg.created_at}

    def get_unread_count(self, obj):
        me = self._me()
        return obj.messages.filter(read_at__isnull=True).exclude(sender=me).count()


class NotificationSerializer(serializers.ModelSerializer):
    """Les textes sont enregistrés en français. En arabe et en anglais : titre traduit + sujet de la demande."""

    # texte déjà écrit dans la langue de la personne, ou réponse libre de l'équipe
    KEEP_BODY = ("request_nearby", "contact_reply")

    class Meta:
        model = Notification
        fields = ("id", "type", "title", "body", "data", "is_read", "created_at")
        read_only_fields = fields

    def to_representation(self, obj):
        row = super().to_representation(obj)
        language = self.context["request"].user.language
        if language != "fr":
            row["title"] = push_text(obj.type, language)[0]
            if obj.type not in self.KEEP_BODY:
                row["body"] = self.context.get("subjects", {}).get(obj.pk, "")
        return row


# --------------------------------------------------------------------------
#  Suivi de mission
# --------------------------------------------------------------------------
class MissionPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MissionPhoto
        fields = ("id", "kind", "image", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_image(self, f):
        return clean_image(f)  # retire la position GPS cachée dans la photo


class MissionScheduleSerializer(serializers.Serializer):
    scheduled_at = serializers.DateTimeField()


# --------------------------------------------------------------------------
#  Évaluations
# --------------------------------------------------------------------------
class ReviewSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True)

    class Meta:
        model = Review
        fields = (
            "id", "mission", "author_name", "rating", "comment",
            "reply", "moderation_status", "created_at",
        )
        read_only_fields = fields


class PublicReviewSerializer(serializers.ModelSerializer):
    """Avis affiché sur la fiche publique d'un artisan : prénom + initiale du client seulement."""

    author_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ("id", "author_name", "rating", "comment", "reply", "created_at")
        read_only_fields = fields

    def get_author_name(self, obj):
        parts = (obj.author.full_name or "").split()
        if not parts:
            return ""
        return f"{parts[0]} {parts[1][0]}." if len(parts) > 1 else parts[0]


class ReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ("rating", "comment")


class PortfolioPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioPhoto
        fields = ("id", "image", "caption", "created_at")
        read_only_fields = fields


class PortfolioPhotoInSerializer(serializers.Serializer):
    MAX_BYTES = 5 * 1024 * 1024

    image = serializers.ImageField()
    caption = serializers.CharField(max_length=80, required=False, allow_blank=True, default="")

    def validate_image(self, f):
        if f.size > self.MAX_BYTES:
            raise serializers.ValidationError("Photo trop lourde (5 Mo maximum).")
        return f


class ProviderPublicProfileSerializer(serializers.ModelSerializer):
    """Fiche publique d'un prestataire (annuaire + détail). Pas de téléphone : le contact
    passe par une demande de devis et la messagerie de l'app."""

    full_name = serializers.CharField(source="user.full_name", read_only=True)
    photo = serializers.ImageField(source="user.photo", read_only=True)
    is_verified = serializers.BooleanField(read_only=True)
    member_since = serializers.IntegerField(source="user.date_joined.year", read_only=True)
    base_wilaya = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()
    badges = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    portfolio = PortfolioPhotoSerializer(many=True, read_only=True)

    class Meta:
        model = ProviderProfile
        fields = (
            "id", "full_name", "photo", "business_name", "legal_status", "bio", "years_experience",
            "base_wilaya", "rating_avg", "reviews_count", "missions_count", "is_available",
            "verification_status", "is_verified", "member_since", "categories", "badges", "portfolio",
            "is_favorite",
        )

    def get_is_favorite(self, obj):
        request = self.context.get("request")
        if request is None or not request.user.is_authenticated:
            return False
        if not hasattr(request, "_favorite_ids"):  # une seule requête, même pour une liste
            request._favorite_ids = set(request.user.favorites.values_list("provider_id", flat=True))
        return obj.pk in request._favorite_ids

    def get_base_wilaya(self, obj):
        w = obj.base_wilaya
        return {"id": w.id, "code": w.code, "name_fr": w.name_fr, "name_ar": w.name_ar} if w else None

    def get_categories(self, obj):
        # .all() profite du prefetch_related("categories__category") de la vue
        return [
            {
                "id": pc.category_id,
                "name_fr": pc.category.name_fr,
                "name_ar": pc.category.name_ar,
                "unit": pc.category.unit,
                "years_experience": pc.years_experience,
                "hourly_rate": pc.hourly_rate,
                "flat_rate": pc.flat_rate,
                "callout_fee": pc.callout_fee,
            }
            for pc in obj.categories.all()
        ]

    def get_badges(self, obj):
        badges = []
        if obj.verification_status == ProviderProfile.Verification.APPROVED:
            badges.append("identite_verifiee")
        if obj.legal_status != ProviderProfile.LegalStatus.UNDECLARED:
            badges.append("professionnel_declare")
        if obj.missions_count >= 20 and obj.rating_avg >= 4.5:
            badges.append("top_prestataire")
        return badges
