from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import (
    Case,
    Count,
    Exists,
    F,
    IntegerField,
    OuterRef,
    Q,
    Subquery,
    When,
)
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import DeviceToken, FavoriteProvider, PortfolioPhoto, ProviderProfile, User
from apps.ai import services as ai
from apps.billing import services as billing
from apps.catalog.models import ProviderCategory
from apps.locations.geo import distance_m

from .models import (
    Conversation,
    Message,
    Mission,
    MissionPhoto,
    Notification,
    Quote,
    RequestDispatch,
    RequestPhoto,
    Review,
    ServiceRequest,
    SuspiciousEvent,
)
from . import attendance, dispatch, fraud
from .notifications import notify, notify_many
from .permissions import IsRequestOwner, IsVerifiedProvider
from .reputation import recompute_provider_reputation
from .serializers import (
    ConversationSerializer,
    MessageCreateSerializer,
    MessageSerializer,
    MissionPhotoSerializer,
    MissionScheduleSerializer,
    MissionSerializer,
    NotificationSerializer,
    ProviderCategorySerializer,
    PortfolioPhotoInSerializer,
    PortfolioPhotoSerializer,
    ProviderPublicProfileSerializer,
    PublicReviewSerializer,
    ProviderSelfSerializer,
    QuoteCreateSerializer,
    QuoteSerializer,
    RequestFeedSerializer,
    RequestPhotoSerializer,
    ReviewCreateSerializer,
    ReviewSerializer,
    ServiceRequestSerializer,
)
from .text_filters import mask_contacts

MAX_PROVIDER_CATEGORIES = 5

MAX_PHOTOS = 4
DRAFT = ServiceRequest.Status.DRAFT
MAX_GPS_ACCURACY_BONUS_M = 100  # marge tolérée pour l'imprécision du GPS
ABSENT_REPORT_BEFORE = 30 * 60  # « client absent » possible 30 min avant le rendez-vous


class ArrivalError(APIException):
    """Erreur 400 avec un code lisible par l'application (gps_required, too_far, …)."""

    status_code = 400

    def __init__(self, code, message, **extra):
        super().__init__({"detail": message, "code": code, **extra})


def check_on_site(mission, data):
    """Le GPS du bricoleur est-il chez le client ? Renvoie la distance en mètres (None si inconnue).

    Une seule lecture de position, envoyée par le bricoleur : rien n'est suivi en arrière-plan.
    """
    try:
        lat, lng = float(data.get("latitude")), float(data.get("longitude"))
    except (TypeError, ValueError):
        raise ArrivalError("gps_required", "Activez le GPS pour confirmer votre arrivée.")
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise ArrivalError("gps_required", "Position GPS invalide.")
    if str(data.get("mocked", "")).lower() in ("true", "1"):
        raise ArrivalError("mock_location", "Position GPS truquée : désactivez l'application de fausse position.")
    req = mission.request
    if req.latitude is not None and req.longitude is not None:
        target, radius = (req.latitude, req.longitude), settings.ARRIVAL_RADIUS_M
    elif req.commune.latitude is not None and req.commune.longitude is not None:
        target, radius = (req.commune.latitude, req.commune.longitude), settings.ARRIVAL_COMMUNE_RADIUS_M
    else:
        return None  # adresse sans aucune position : rien à comparer
    try:
        accuracy = min(max(float(data.get("accuracy") or 0), 0), MAX_GPS_ACCURACY_BONUS_M)
    except (TypeError, ValueError):
        accuracy = 0
    meters = distance_m(lat, lng, *target)
    if meters > radius + accuracy:
        raise ArrivalError(
            "too_far", f"Vous êtes à {round(meters)} m de l'adresse du client.", distance_m=round(meters),
        )
    return round(meters)


def cancel_mission(mission, *, refund_reason=None):
    """Annule une mission non démarrée ; rend les points au bricoleur si refund_reason est donné
    et si les règles anti-complicité l'autorisent. Renvoie True si les points ont été rendus."""
    if refund_reason and not fraud.check_refund(mission, refund_reason):
        refund_reason = None
    with transaction.atomic():
        mission.status = Mission.Status.CANCELLED
        fields = ["status", "updated_at"]
        if refund_reason:
            mission.points_refunded_at = timezone.now()
            fields.append("points_refunded_at")
        mission.save(update_fields=fields)
        mission.request.status = ServiceRequest.Status.CANCELLED
        mission.request.save(update_fields=["status", "updated_at"])
        mission.quote.status = Quote.Status.REJECTED
        mission.quote.save(update_fields=["status", "updated_at"])
        if refund_reason:
            billing.refund_contact(mission, refund_reason)
    return bool(refund_reason)


class ServiceRequestViewSet(viewsets.ModelViewSet):
    """Demandes de service — vue côté client (le propriétaire)."""

    serializer_class = ServiceRequestSerializer
    permission_classes = [IsAuthenticated, IsRequestOwner]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "category"]
    throttle_scope = "requests"

    def get_queryset(self):
        return (
            ServiceRequest.objects
            .filter(client=self.request.user)
            .select_related("category", "wilaya", "commune", "address")
            .prefetch_related("photos")
            .annotate(
                quotes_count=Count("quotes", distinct=True),
                dispatched_count=Count("dispatches", distinct=True),
            )
            .order_by("-created_at")
        )

    def _require_client_terms(self):
        if self.request.user.client_terms_required:
            raise PermissionDenied({
                "detail": "Acceptez les conditions d'utilisation avant de publier une demande "
                          "(fermez puis rouvrez l'application).",
                "code": "client_terms_required",
            })

    def perform_create(self, serializer):
        publish_now = str(self.request.data.get("publish_now", "")).lower() in {"1", "true", "yes"}
        if publish_now:
            self._require_client_terms()  # avant d'enregistrer : pas de brouillon orphelin
        instance = serializer.save()
        if publish_now:
            self._publish(instance)

    def _assert_draft(self, instance):
        if instance.status != DRAFT:
            raise ValidationError("Seule une demande en brouillon peut être modifiée ou supprimée.")

    def perform_update(self, serializer):
        self._assert_draft(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._assert_draft(instance)
        instance.delete()

    def _active_count(self):
        return ServiceRequest.objects.filter(
            client=self.request.user, status__in=ServiceRequest.ACTIVE_STATUSES
        ).count()

    def _publish(self, instance):
        self._require_client_terms()
        if instance.status not in {DRAFT, ServiceRequest.Status.EXPIRED}:
            raise ValidationError("Cette demande ne peut pas être publiée.")
        if self._active_count() >= settings.MAX_ACTIVE_REQUESTS_PER_CLIENT:
            raise ValidationError(
                f"Limite de {settings.MAX_ACTIVE_REQUESTS_PER_CLIENT} demandes actives atteinte (RG-03)."
            )
        if not instance.photos.exists() and not instance.description:
            raise ValidationError("Ajoutez au moins une description ou une photo avant de publier.")
        if instance.status == ServiceRequest.Status.EXPIRED:
            instance.dispatches.all().delete()  # republication : on repart de la 1re vague
        instance.publish()
        # envoi immédiat aux bricoleurs les plus proches (1re vague)
        instance.dispatched_count = dispatch.send_wave(instance)
        if instance.dispatched_count == 0:
            notify(
                instance.client, "request_no_provider", "Recherche en cours",
                "Aucun bricoleur n'est disponible près de chez vous pour l'instant. "
                "Nous continuons à chercher et vous prévenons dès qu'un devis arrive.",
                data={"request_id": instance.id},
            )

    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        instance = self.get_object()
        self._publish(instance)
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        instance = self.get_object()
        if instance.status not in ServiceRequest.ACTIVE_STATUSES and instance.status != DRAFT:
            raise ValidationError("Cette demande ne peut plus être annulée.")
        mission = Mission.objects.filter(request=instance).select_related("quote", "request").first()
        if mission is not None:
            if mission.status not in (Mission.Status.PLANNED, Mission.Status.CONFIRMED):
                raise ValidationError("L'artisan est déjà sur place : la demande ne peut plus être annulée.")
            refundable = mission.points_status == "reserved"
            refunded = cancel_mission(mission, refund_reason="Client a annulé" if refundable else None)
            notify(mission.provider, "mission_cancelled", "Mission annulée",
                   "Le client a annulé." + (" Vos points vous sont rendus." if refunded else ""),
                   data={"mission_id": mission.id})
            instance.refresh_from_db()
            return Response(self.get_serializer(instance).data)
        instance.status = ServiceRequest.Status.CANCELLED
        instance.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def photos(self, request, pk=None):
        instance = self.get_object()
        if instance.status not in {DRAFT, *ServiceRequest.ACTIVE_STATUSES}:
            raise ValidationError("Demande clôturée : ajout de photo impossible.")
        if instance.photos.count() >= MAX_PHOTOS:
            raise ValidationError(f"Maximum {MAX_PHOTOS} photos par demande.")
        serializer = RequestPhotoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(request=instance, order=instance.photos.count())
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["delete"], url_path=r"photos/(?P<photo_id>\d+)")
    def delete_photo(self, request, pk=None, photo_id=None):
        instance = self.get_object()
        deleted, _ = RequestPhoto.objects.filter(request=instance, pk=photo_id).delete()
        if not deleted:
            raise ValidationError("Photo introuvable.")
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["get"])
    def quotes(self, request, pk=None):
        """Devis reçus pour cette demande — réservé au client propriétaire (comparaison)."""
        instance = self.get_object()  # IsRequestOwner appliqué
        qs = (
            instance.quotes.select_related("provider__provider_profile")
            .order_by("amount", "-created_at")
        )
        return Response(QuoteSerializer(qs, many=True).data)


# ==========================================================================
#  Prestataire : profil + catégories
# ==========================================================================
def _provider_profile(user):
    profile = getattr(user, "provider_profile", None)
    if profile is None:
        raise PermissionDenied("Aucun profil prestataire. Activez le rôle prestataire d'abord.")
    return profile


class ProviderProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProviderSelfSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return _provider_profile(self.request.user)


class ProviderPortfolioView(generics.GenericAPIView):
    """Galerie de l'artisan connecté : GET (ses photos), POST (multipart « image » + « caption »)."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        profile = _provider_profile(request.user)
        return Response(PortfolioPhotoSerializer(profile.portfolio.all(), many=True, context={"request": request}).data)

    def post(self, request):
        profile = _provider_profile(request.user)
        if profile.portfolio.count() >= PortfolioPhoto.MAX_PER_PROVIDER:
            raise ValidationError(f"{PortfolioPhoto.MAX_PER_PROVIDER} photos maximum : supprimez-en une d'abord.")
        s = PortfolioPhotoInSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        photo = PortfolioPhoto.objects.create(provider=profile, **s.validated_data)
        return Response(
            PortfolioPhotoSerializer(photo, context={"request": request}).data, status=status.HTTP_201_CREATED
        )


class ProviderPortfolioItemView(generics.GenericAPIView):
    """DELETE /api/provider/portfolio/<id>/ : retirer une de ses photos (et le fichier)."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        profile = _provider_profile(request.user)
        photo = PortfolioPhoto.objects.filter(pk=pk, provider=profile).first()
        if photo is None:
            return Response({"detail": "Photo introuvable."}, status=status.HTTP_404_NOT_FOUND)
        photo.image.delete(save=False)
        photo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProviderCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = ProviderCategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            ProviderCategory.objects.filter(provider__user=self.request.user)
            .select_related("category")
            .order_by("category__order", "category__name_fr")
        )

    def perform_create(self, serializer):
        profile = _provider_profile(self.request.user)
        if profile.categories.count() >= MAX_PROVIDER_CATEGORIES:
            raise ValidationError(f"Maximum {MAX_PROVIDER_CATEGORIES} catégories.")
        if profile.categories.filter(category=serializer.validated_data["category"]).exists():
            raise ValidationError("Catégorie déjà ajoutée.")
        serializer.save(provider=profile)


# ==========================================================================
#  Fil des demandes (prestataire vérifié)
# ==========================================================================
_URGENCY_RANK = Case(
    When(urgency=ServiceRequest.Urgency.IMMEDIATE, then=0),
    When(urgency=ServiceRequest.Urgency.TODAY, then=1),
    When(urgency=ServiceRequest.Urgency.THIS_WEEK, then=2),
    default=3,
    output_field=IntegerField(),
)


class RequestFeedViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = RequestFeedSerializer
    permission_classes = [IsAuthenticated, IsVerifiedProvider]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["category", "urgency"]

    def _profile(self):
        return _provider_profile(self.request.user)

    def get_queryset(self):
        """Uniquement les demandes envoyées à ce bricoleur (il fait partie des plus proches)."""
        profile = self._profile()
        mine = RequestDispatch.objects.filter(request=OuterRef("pk"), provider=profile)
        return (
            ServiceRequest.objects.filter(
                Exists(mine),
                status__in=[ServiceRequest.Status.PUBLISHED, ServiceRequest.Status.QUOTES_RECEIVED],
            )
            .exclude(client=self.request.user)
            .select_related("category", "commune", "wilaya")
            .prefetch_related("photos")
            .annotate(u_rank=_URGENCY_RANK, my_distance=Subquery(mine.values("distance_km")[:1]))
            .order_by("u_rank", F("my_distance").asc(nulls_last=True), "-published_at")
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["provider"] = self._profile()
        if self.action == "list":
            page_ids = list(self.filter_queryset(self.get_queryset()).values_list("id", flat=True))
            ctx["quoted_ids"] = set(
                Quote.objects.filter(provider=self.request.user, request_id__in=page_ids)
                .values_list("request_id", flat=True)
            )
        return ctx


# ==========================================================================
#  Devis
# ==========================================================================
class QuoteViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status", "request"]

    def get_serializer_class(self):
        return QuoteCreateSerializer if self.action == "create" else QuoteSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsVerifiedProvider()]
        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user
        return (
            Quote.objects.filter(Q(provider=user) | Q(request__client=user))
            .select_related("request", "provider__provider_profile")
            .order_by("-created_at")
        )

    def create(self, request, *args, **kwargs):
        if request.user.pro_terms_required:
            raise PermissionDenied(
                {
                    "detail": "Acceptez les conditions des professionnels avant d'envoyer un devis.",
                    "code": "pro_terms_required",
                }
            )
        req = self._get_open_request(request.data.get("request"))
        profile = _provider_profile(request.user)
        self._check_provider_can_serve(profile, req)
        if Quote.objects.filter(request=req, provider=request.user).exists():
            raise ValidationError("Vous avez déjà envoyé un devis pour cette demande.")

        s = QuoteCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        with transaction.atomic():
            quote = Quote.objects.create(
                request=req,
                provider=request.user,
                valid_until=Quote.default_validity(),
                **s.validated_data,
            )
            if req.status == ServiceRequest.Status.PUBLISHED:
                req.status = ServiceRequest.Status.QUOTES_RECEIVED
                req.save(update_fields=["status", "updated_at"])
            Conversation.objects.get_or_create(
                request=req, provider=request.user, defaults={"client": req.client}
            )
        notify(
            req.client, "quote_received", "Nouveau devis reçu",
            f"{request.user.full_name or 'Un prestataire'} a répondu à « {req.title} ».",
            data={"request_id": req.id, "quote_id": quote.id},
        )
        return Response(QuoteSerializer(quote).data, status=status.HTTP_201_CREATED)

    @staticmethod
    def _get_open_request(request_id):
        try:
            req = ServiceRequest.objects.select_related("category", "commune").get(pk=request_id)
        except (ServiceRequest.DoesNotExist, TypeError, ValueError):
            raise ValidationError({"request": "Demande introuvable."})
        if req.status not in [ServiceRequest.Status.PUBLISHED, ServiceRequest.Status.QUOTES_RECEIVED]:
            raise ValidationError({"request": "Cette demande n'accepte plus de devis."})
        return req

    @staticmethod
    def _check_provider_can_serve(profile, req):
        if billing.is_blocked(profile):
            raise PermissionDenied(billing.blocked_message(billing.account_for(profile)))
        # seuls les bricoleurs à qui la demande a été envoyée (les plus proches) peuvent répondre
        if not RequestDispatch.objects.filter(request=req, provider=profile).exists():
            raise ValidationError(
                "Cette demande a été envoyée aux bricoleurs les plus proches du client, pas à vous."
            )

    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        quote = self.get_object()
        if quote.provider_id != request.user.id:
            raise PermissionDenied("Ce devis n'est pas le vôtre.")
        if quote.status != Quote.Status.SENT:
            raise ValidationError("Ce devis ne peut plus être retiré.")
        quote.status = Quote.Status.WITHDRAWN
        quote.save(update_fields=["status", "updated_at"])
        return Response(QuoteSerializer(quote).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        quote = self.get_object()
        req = quote.request
        if req.client_id != request.user.id:
            raise PermissionDenied("Vous n'êtes pas le client de cette demande.")
        if quote.status != Quote.Status.SENT:
            raise ValidationError("Ce devis n'est plus disponible.")
        if quote.valid_until < timezone.now():
            raise ValidationError("Ce devis a expiré.")
        if req.status not in [ServiceRequest.Status.PUBLISHED, ServiceRequest.Status.QUOTES_RECEIVED]:
            raise ValidationError("Cette demande est déjà attribuée ou clôturée.")

        rejected_providers = list(
            req.quotes.exclude(pk=quote.pk).filter(status=Quote.Status.SENT)
            .values_list("provider_id", flat=True)
        )
        with transaction.atomic():
            quote.status = Quote.Status.ACCEPTED
            quote.save(update_fields=["status", "updated_at"])
            req.quotes.exclude(pk=quote.pk).filter(status=Quote.Status.SENT).update(
                status=Quote.Status.REJECTED
            )
            req.status = ServiceRequest.Status.ASSIGNED
            req.save(update_fields=["status", "updated_at"])
            mission = Mission.objects.create(
                request=req, quote=quote, provider=quote.provider, amount_due=quote.amount,
            )
            # Verrouille les conversations des prestataires non retenus (lecture seule).
            req.conversations.exclude(provider=quote.provider).update(is_locked=True)
            # le client est contacté : 25 points pour le bricoleur retenu
            profile = getattr(quote.provider, "provider_profile", None)
            if profile is not None:
                billing.charge_contact(profile, mission)

        notify(
            quote.provider, "quote_accepted", "Devis accepté",
            f"Votre devis pour « {req.title} » a été accepté. Les coordonnées sont partagées.",
            data={"request_id": req.id, "mission_id": mission.id},
        )
        if rejected_providers:
            notify_many(
                User.objects.filter(id__in=rejected_providers),
                "quote_rejected", "Devis non retenu",
                f"Le client a choisi une autre offre pour « {req.title} ».",
                data={"request_id": req.id},
            )
        return Response(MissionSerializer(mission).data, status=status.HTTP_201_CREATED)


# ==========================================================================
#  Missions : suivi (RDV, démarrage, fin, paiement, avis)
# ==========================================================================
class MissionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = MissionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status"]

    def get_queryset(self):
        user = self.request.user
        return (
            Mission.objects.filter(Q(provider=user) | Q(request__client=user))
            .select_related(
                "request__category", "request__wilaya", "request__commune",
                "request__address", "request__client", "provider__provider_profile", "quote",
            )
            .prefetch_related("request__photos", "photos")
            .order_by("-created_at")
        )

    # --- helpers -------------------------------------------------------
    def _is_client(self, mission):
        return mission.request.client_id == self.request.user.id

    def _is_provider(self, mission):
        return mission.provider_id == self.request.user.id

    def _reply(self, mission):
        mission.refresh_from_db()
        return Response(MissionSerializer(mission, context=self.get_serializer_context()).data)

    def _set_request_status(self, mission, new_status):
        mission.request.status = new_status
        mission.request.save(update_fields=["status", "updated_at"])

    # --- planification -----------------------------------------------
    @action(detail=True, methods=["post"])
    def schedule(self, request, pk=None):
        mission = self.get_object()
        if mission.status not in (Mission.Status.PLANNED, Mission.Status.CONFIRMED):
            raise ValidationError("La mission ne peut plus être replanifiée.")
        s = MissionScheduleSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        mission.scheduled_at = s.validated_data["scheduled_at"]
        # une nouvelle proposition annule les confirmations précédentes
        mission.confirmed_by_client = self._is_client(mission)
        mission.confirmed_by_provider = self._is_provider(mission)
        mission.status = Mission.Status.PLANNED
        # nouveau rendez-vous : la question au client sera reposée après cette date
        mission.attendance_asked_at = mission.client_says_came = mission.client_answered_at = None
        mission.save(update_fields=[
            "scheduled_at", "confirmed_by_client", "confirmed_by_provider", "status",
            "attendance_asked_at", "client_says_came", "client_answered_at", "updated_at",
        ])
        other = mission.provider if self._is_client(mission) else mission.request.client
        notify(other, "mission_scheduled", "Proposition de rendez-vous",
               f"Créneau proposé pour « {mission.request.title} ».",
               data={"mission_id": mission.id})
        return self._reply(mission)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        mission = self.get_object()
        if not mission.scheduled_at:
            raise ValidationError("Aucun créneau proposé.")
        if self._is_client(mission):
            mission.confirmed_by_client = True
        if self._is_provider(mission):
            mission.confirmed_by_provider = True
        if mission.confirmed_by_client and mission.confirmed_by_provider:
            mission.status = Mission.Status.CONFIRMED
        mission.save(update_fields=["confirmed_by_client", "confirmed_by_provider", "status", "updated_at"])
        return self._reply(mission)

    # --- exécution ---------------------------------------------------
    @action(detail=True, methods=["post"])
    def arrive(self, request, pk=None):
        """« Je suis arrivé » : le GPS confirme la présence chez le client, l'intervention démarre
        et les points réservés deviennent définitifs."""
        mission = self.get_object()
        if not self._is_provider(mission):
            raise PermissionDenied("Seul le prestataire confirme son arrivée.")
        if mission.arrived_at:
            return self._reply(mission)
        if mission.status not in (Mission.Status.PLANNED, Mission.Status.CONFIRMED):
            raise ValidationError("Mission non démarrable dans cet état.")
        meters = check_on_site(mission, request.data)
        now = timezone.now()
        mission.arrived_at = now
        mission.arrival_distance_m = meters
        mission.status = Mission.Status.IN_PROGRESS
        mission.started_at = now
        mission.attendance_asked_at = None  # arrivé en retard : on redemande après le travail
        mission.save(update_fields=[
            "arrived_at", "arrival_distance_m", "status", "started_at", "attendance_asked_at", "updated_at",
        ])
        self._set_request_status(mission, ServiceRequest.Status.IN_PROGRESS)
        notify(mission.request.client, "mission_started", "Votre artisan est arrivé",
               f"Il est sur place pour « {mission.request.title} ».", data={"mission_id": mission.id})
        return self._reply(mission)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        """Ancienne action : démarrer passe désormais par « Je suis arrivé » (GPS)."""
        mission = self.get_object()
        if not self._is_provider(mission):
            raise PermissionDenied("Seul le prestataire démarre la mission.")
        if not mission.arrived_at:
            raise ArrivalError("arrival_required", "Appuyez sur « Je suis arrivé » une fois chez le client.")
        return self._reply(mission)

    @action(detail=True, methods=["post"])
    def attendance(self, request, pk=None):
        """Le client répond à « L'artisan est-il venu ? » ({"came": true|false})."""
        mission = self.get_object()
        if not self._is_client(mission):
            raise PermissionDenied("Seul le client répond à cette question.")
        came = request.data.get("came")
        if not isinstance(came, bool):
            raise ValidationError({"came": "Répondez par oui ou non."})
        if attendance.record_answer(mission, came) is None:
            raise ValidationError("Cette question n'est pas (ou plus) ouverte pour cette mission.")
        return self._reply(mission)

    @action(detail=True, methods=["post"])
    def work(self, request, pk=None):
        """Le client répond à « Travail effectué ? » ({"done": true|false})."""
        mission = self.get_object()
        if not self._is_client(mission):
            raise PermissionDenied("Seul le client répond à cette question.")
        done = request.data.get("done")
        if not isinstance(done, bool):
            raise ValidationError({"done": "Répondez par oui ou non."})
        if attendance.record_work(mission, done) is None:
            raise ValidationError("Cette question n'est pas (ou plus) ouverte pour cette mission.")
        return self._reply(mission)

    @action(detail=True, methods=["post"], url_path="client-absent")
    def client_absent(self, request, pk=None):
        """Le bricoleur est venu (GPS) mais le client n'est pas là : mission annulée, points rendus."""
        mission = self.get_object()
        if not self._is_provider(mission):
            raise PermissionDenied("Seul le prestataire signale l'absence du client.")
        if mission.status not in (Mission.Status.PLANNED, Mission.Status.CONFIRMED) or mission.arrived_at:
            raise ValidationError("Signalement impossible dans cet état.")
        if not mission.scheduled_at:
            raise ValidationError("Fixez d'abord un rendez-vous avec le client.")
        if (mission.scheduled_at - timezone.now()).total_seconds() > ABSENT_REPORT_BEFORE:
            raise ValidationError("Le rendez-vous n'est pas encore arrivé.")
        if mission.points_status != "reserved":
            raise ValidationError("Délai dépassé : signalez le problème au support.")
        check_on_site(mission, request.data)
        mission.client_absent_at = timezone.now()
        mission.save(update_fields=["client_absent_at", "updated_at"])
        cancel_mission(mission, refund_reason="Client absent")
        notify(mission.request.client, "mission_cancelled", "Artisan venu, vous étiez absent",
               f"L'artisan dit être venu pour « {mission.request.title} » sans vous trouver. La mission est "
               "annulée. Si c'est faux, ouvrez la mission et appuyez sur « C'est faux, j'étais là ».",
               data={"mission_id": mission.id})
        return self._reply(mission)

    @action(detail=True, methods=["post"], url_path="contest-absence")
    def contest_absence(self, request, pk=None):
        """Le client conteste « client absent » : l'artisan perd les points rendus, l'admin vérifie."""
        mission = self.get_object()
        if not self._is_client(mission):
            raise PermissionDenied("Seul le client peut contester.")
        if mission.client_absent_at is None or mission.absence_contested_at is not None:
            raise ValidationError("Rien à contester pour cette mission.")
        if timezone.now() > mission.client_absent_at + timedelta(hours=settings.CONTEST_ABSENCE_HOURS):
            raise ValidationError("Le délai pour contester est dépassé : contactez BRICOOL.")
        updated = Mission.objects.filter(pk=mission.pk, absence_contested_at__isnull=True).update(
            absence_contested_at=timezone.now(), points_refunded_at=None,
        )
        if not updated:  # contesté en même temps par une autre requête
            return self._reply(mission)
        billing.revoke_refund(mission, "Absence contestée par le client")
        fraud.flag(
            SuspiciousEvent.Kind.ABSENCE_CONTESTED, provider=mission.provider, client=mission.request.client,
            mission=mission, details="L'artisan a déclaré « client absent », le client affirme qu'il était là. "
                                     "Les points rendus à l'artisan ont été repris.",
        )
        notify(mission.provider, "absence_contested", "Absence contestée",
               f"Le client affirme qu'il était présent pour « {mission.request.title} ». "
               "Les points vous ont été repris ; BRICOOL va vérifier.", data={"mission_id": mission.id})
        return self._reply(mission)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        mission = self.get_object()
        if not self._is_provider(mission):
            raise PermissionDenied("Seul le prestataire clôture l'intervention.")
        if mission.status != Mission.Status.IN_PROGRESS:
            raise ValidationError("La mission n'est pas en cours.")
        mission.status = Mission.Status.COMPLETED
        mission.ended_at = mission.attendance_asked_at = timezone.now()
        mission.save(update_fields=["status", "ended_at", "attendance_asked_at", "updated_at"])
        self._set_request_status(mission, ServiceRequest.Status.COMPLETED)
        recompute_provider_reputation(mission.provider)
        notify(mission.request.client, "mission_completed", "Le travail est-il effectué ?",
               f"L'artisan dit avoir terminé « {mission.request.title[:60]} ». Répondez par effectué ou non "
               f"effectué. Sans réponse sous {settings.WORK_AUTO_CONFIRM_HOURS} h, il sera considéré comme effectué.",
               data={"mission_id": mission.id})
        return self._reply(mission)

    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser, FormParser])
    def photos(self, request, pk=None):
        mission = self.get_object()
        if not self._is_provider(mission):
            raise PermissionDenied("Seul le prestataire ajoute des photos de mission.")
        s = MissionPhotoSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if s.validated_data["kind"] not in (MissionPhoto.Kind.BEFORE, MissionPhoto.Kind.AFTER):
            raise ValidationError("kind invalide.")
        s.save(mission=mission)
        return Response(s.data, status=status.HTTP_201_CREATED)

    # --- paiement (espèces) ----------------------------------------
    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        mission = self.get_object()
        if not self._is_client(mission):
            raise PermissionDenied("Seul le client confirme avoir payé.")
        if mission.status not in (Mission.Status.COMPLETED, Mission.Status.PAID):
            raise ValidationError("La mission n'est pas terminée.")
        mission.paid_at = mission.paid_at or timezone.now()
        if mission.payment_confirmed_by_provider:
            mission.status = Mission.Status.PAID
        mission.save(update_fields=["paid_at", "status", "updated_at"])
        notify(mission.provider, "payment_declared", "Paiement déclaré",
               f"Le client indique avoir payé « {mission.request.title} ».", data={"mission_id": mission.id})
        return self._reply(mission)

    @action(detail=True, methods=["post"], url_path="confirm-payment")
    def confirm_payment(self, request, pk=None):
        mission = self.get_object()
        if not self._is_provider(mission):
            raise PermissionDenied("Seul le prestataire confirme la réception du paiement.")
        mission.payment_confirmed_by_provider = True
        if mission.paid_at:
            mission.status = Mission.Status.PAID
        mission.save(update_fields=["payment_confirmed_by_provider", "status", "updated_at"])
        return self._reply(mission)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        mission = self.get_object()
        if mission.status not in (Mission.Status.PLANNED, Mission.Status.CONFIRMED):
            raise ValidationError("Une mission démarrée ne peut plus être annulée ici (ouvrir un litige).")
        late = (
            self._is_client(mission)
            and mission.scheduled_at
            and (mission.scheduled_at - timezone.now()).total_seconds() < 2 * 3600
        )
        # le client annule : le bricoleur récupère ses points (pas s'il annule lui-même :
        # il a déjà reçu les coordonnées du client)
        refundable = self._is_client(mission) and mission.points_status == "reserved"
        refunded = cancel_mission(mission, refund_reason="Client a annulé" if refundable else None)
        other = mission.provider if self._is_client(mission) else mission.request.client
        body = "Annulation tardive (< 2 h)." if late else "La mission a été annulée."
        if refunded:
            body += " Vos points vous sont rendus."
        notify(other, "mission_cancelled", "Mission annulée", body, data={"mission_id": mission.id})
        return self._reply(mission)

    # --- évaluation (client -> prestataire) -----------------------
    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        mission = self.get_object()
        if not self._is_client(mission):
            raise PermissionDenied("Seul le client évalue le prestataire.")
        if mission.status not in (Mission.Status.COMPLETED, Mission.Status.PAID):
            raise ValidationError("La mission doit être terminée.")
        if hasattr(mission, "review"):
            raise ValidationError("Vous avez déjà laissé un avis.")
        s = ReviewCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        # modération IA : un avis injurieux / frauduleux attend une validation manuelle
        needs_review, verdict = ai.review_needs_moderation(s.validated_data.get("comment", ""))
        review = Review.objects.create(
            mission=mission, author=mission.request.client, target=mission.provider,
            moderation_status=Review.Moderation.PENDING if needs_review else Review.Moderation.APPROVED,
            **s.validated_data,
        )
        ai.record_review_verdict(review, verdict)
        # faux client (même téléphone, ou demande faite chez l'artisan) : l'avis attend l'administrateur
        suspicious = fraud.fake_review_reason(mission)
        if suspicious:
            Review.objects.filter(pk=review.pk).update(moderation_status=Review.Moderation.PENDING)
            review.refresh_from_db()
            fraud.flag(SuspiciousEvent.Kind.FAKE_REVIEW, provider=mission.provider,
                       client=mission.request.client, mission=mission,
                       details=f"{suspicious} L'avis ({review.rating}★) ne compte pas tant qu'il n'est pas validé.")
        self._set_request_status(mission, ServiceRequest.Status.EVALUATED)
        recompute_provider_reputation(mission.provider)
        notify(mission.provider, "review_received", "Nouvel avis",
               f"{review.rating}★ pour « {mission.request.title} ».", data={"mission_id": mission.id})
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewReplyView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk=None):
        try:
            review = Review.objects.select_related("target").get(pk=pk)
        except Review.DoesNotExist:
            raise ValidationError("Avis introuvable.")
        if review.target_id != request.user.id:
            raise PermissionDenied("Vous ne pouvez répondre qu'à vos propres avis.")
        if review.reply:
            raise ValidationError("Une réponse existe déjà.")
        reply = (request.data.get("reply") or "").strip()
        if not reply:
            raise ValidationError({"reply": "Réponse vide."})
        review.reply = reply
        review.save(update_fields=["reply"])
        return Response(ReviewSerializer(review).data)


# ==========================================================================
#  Fiche prestataire publique
# ==========================================================================
class PublicProviderViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Fiche publique d'un prestataire validé (consultée depuis un devis reçu).

    Pas de liste : le client ne choisit pas dans un annuaire, la demande part
    automatiquement aux bricoleurs les plus proches (voir dispatch.py).
    """

    permission_classes = [AllowAny]
    serializer_class = ProviderPublicProfileSerializer

    def get_queryset(self):
        return (
            ProviderProfile.objects.filter(
                verification_status=ProviderProfile.Verification.APPROVED,
                user__is_active=True,
            )
            .select_related("user", "base_wilaya")
            .prefetch_related("categories__category", "portfolio")
        )

    @action(detail=True, methods=["get"])
    def reviews(self, request, pk=None):
        profile = self.get_object()
        qs = (
            Review.objects.filter(
                target=profile.user, moderation_status=Review.Moderation.APPROVED
            )
            .select_related("author")
            .order_by("-created_at")
        )
        page = self.paginate_queryset(qs)
        data = PublicReviewSerializer(page if page is not None else qs, many=True).data
        return self.get_paginated_response(data) if page is not None else Response(data)


class FavoriteProvidersView(generics.GenericAPIView):
    """Artisans favoris du client : GET (liste), POST {"provider": id} (ajouter)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        profiles = (
            ProviderProfile.objects.filter(favorited_by__user=request.user, user__is_active=True)
            .select_related("user", "base_wilaya")
            .prefetch_related("categories__category", "portfolio")
            .order_by("-favorited_by__created_at")
        )
        return Response(ProviderPublicProfileSerializer(profiles, many=True, context={"request": request}).data)

    def post(self, request):
        pk = request.data.get("provider")
        profile = (
            ProviderProfile.objects.filter(
                pk=pk, user__is_active=True, verification_status=ProviderProfile.Verification.APPROVED,
            ).exclude(user=request.user).first()
            if str(pk).isdecimal() else None
        )
        if profile is None:
            raise ValidationError("Artisan introuvable.")
        FavoriteProvider.objects.get_or_create(user=request.user, provider=profile)
        return Response({"is_favorite": True}, status=status.HTTP_201_CREATED)


class FavoriteProviderItemView(generics.GenericAPIView):
    """DELETE /api/favorites/<id de l'artisan>/ : retirer des favoris."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        FavoriteProvider.objects.filter(user=request.user, provider_id=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ==========================================================================
#  Messagerie
# ==========================================================================
class ConversationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return (
            Conversation.objects.filter(Q(client=user) | Q(provider=user))
            .select_related("request", "client", "provider__provider_profile")
            .prefetch_related("messages")
        )

    @action(detail=True, methods=["get", "post"])
    def messages(self, request, pk=None):
        conv = self.get_object()
        if request.method == "GET":
            qs = conv.messages.select_related("conversation").order_by("created_at")
            self._mark_read(conv)
            page = self.paginate_queryset(qs)
            data = MessageSerializer(page if page is not None else qs, many=True, context={"request": request}).data
            return self.get_paginated_response(data) if page is not None else Response(data)

        # POST : envoyer un message
        if conv.is_locked:
            raise ValidationError("Conversation verrouillée (une autre offre a été retenue).")
        if conv.request.status in (
            ServiceRequest.Status.CANCELLED, ServiceRequest.Status.EXPIRED, ServiceRequest.Status.CLOSED,
        ):
            raise ValidationError("Cette demande est clôturée.")

        s = MessageCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        body = s.validated_data.get("body", "")
        filtered, was_filtered = (body, False)
        if body and not conv.contacts_unlocked:
            filtered, was_filtered = mask_contacts(body)

        msg = Message.objects.create(
            conversation=conv,
            sender=request.user,
            type=s.validated_data.get("type", Message.Type.TEXT),
            body=filtered,
            body_raw=body if was_filtered else "",
            was_filtered=was_filtered,
            attachment=s.validated_data.get("attachment"),
        )
        conv.last_message_at = msg.created_at
        conv.save(update_fields=["last_message_at"])
        ai.moderate_message_async(msg, conv.contacts_unlocked)

        other = conv.provider if request.user.id == conv.client_id else conv.client
        notify(
            other, "new_message", "Nouveau message",
            f"{request.user.full_name or 'Message'} · {conv.request.title}",
            data={"conversation_id": conv.id, "request_id": conv.request_id},
        )
        return Response(MessageSerializer(msg, context={"request": request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        return Response({"marked_read": self._mark_read(self.get_object())})

    def _mark_read(self, conv):
        """Messages lus : les notifications « Nouveau message » de cette conversation le sont aussi."""
        user = self.request.user
        updated = conv.messages.filter(read_at__isnull=True).exclude(sender=user).update(read_at=timezone.now())
        if updated:
            Notification.objects.filter(
                recipient=user, type="new_message", is_read=False, data__conversation_id=conv.id
            ).update(is_read=True)
        return updated


class MessageFlagView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk=None):
        try:
            msg = Message.objects.select_related("conversation").get(pk=pk)
        except Message.DoesNotExist:
            raise ValidationError("Message introuvable.")
        if not msg.conversation.involves(request.user):
            raise PermissionDenied("Accès refusé.")
        msg.flagged = True
        msg.save(update_fields=["flagged"])
        return Response({"flagged": True})


# ==========================================================================
#  Notifications & appareils (push)
# ==========================================================================
class NotificationViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["is_read", "type"]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        items = list(page if page is not None else qs)
        context = {**self.get_serializer_context(), "subjects": self._subjects(items)}
        data = NotificationSerializer(items, many=True, context=context).data
        return self.get_paginated_response(data) if page is not None else Response(data)

    def _subjects(self, items):
        """Titre de la demande concernée par chaque notification (deux requêtes au plus)."""
        missions = {n.data.get("mission_id") for n in items} - {None}
        requests = {n.data.get("request_id") for n in items} - {None}
        by_mission = dict(
            Mission.objects.filter(pk__in=missions).values_list("pk", "request__title")
        ) if missions else {}
        by_request = dict(
            ServiceRequest.objects.filter(pk__in=requests).values_list("pk", "title")
        ) if requests else {}
        return {
            n.pk: by_mission.get(n.data.get("mission_id")) or by_request.get(n.data.get("request_id")) or ""
            for n in items
        }

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        return Response({"unread": self.get_queryset().filter(is_read=False).count()})

    @action(detail=False, methods=["post"])
    def read_all(self, request):
        n = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"marked_read": n})

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        Notification.objects.filter(pk=pk, recipient=request.user).update(is_read=True)
        return Response({"is_read": True})


class DeviceRegisterView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = (request.data.get("token") or "").strip()
        if not token:
            raise ValidationError({"token": "Jeton manquant."})
        platform = request.data.get("platform", "android")
        # un téléphone passe d'un compte à l'autre : le jeton suit le dernier compte connecté
        DeviceToken.objects.update_or_create(token=token, defaults={"user": request.user, "platform": platform})
        fraud.remember_device(request.user, token)
        return Response({"registered": True}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        token = (request.data.get("token") or "").strip()
        request.user.devices.filter(token=token).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
