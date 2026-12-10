from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .geo import haversine_km
from .models import Address, Commune, Wilaya
from .serializers import AddressSerializer, CommuneSerializer, WilayaSerializer


class WilayaViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = WilayaSerializer
    queryset = Wilaya.objects.all().order_by("code")
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["is_active"]


MAX_NEAREST_KM = 40  # au-delà, la position est hors des wilayas couvertes


class CommuneViewSet(viewsets.ReadOnlyModelViewSet):
    """Communes. ?search= cherche par nom (FR ou AR) ou code postal ; /nearest/?lat=&lng= trouve
    la commune la plus proche d'une position GPS (calcul fait ici : la position ne part chez personne)."""

    permission_classes = [AllowAny]
    serializer_class = CommuneSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["wilaya"]

    def get_queryset(self):
        qs = Commune.objects.select_related("wilaya").order_by("name_fr")
        term = (self.request.query_params.get("search") or "").strip()
        if term:
            if term.isdigit():
                qs = qs.filter(postal_code__startswith=term)
            else:
                qs = qs.filter(Q(name_fr__icontains=term) | Q(name_ar__icontains=term))
            qs = qs.filter(wilaya__is_active=True)
        return qs

    @action(detail=False, methods=["get"])
    def nearest(self, request):
        try:
            lat = float(request.query_params["lat"])
            lng = float(request.query_params["lng"])
        except (KeyError, TypeError, ValueError):
            raise ValidationError({"detail": "Paramètres lat et lng obligatoires."})
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValidationError({"detail": "Position invalide."})

        # préfiltre grossier (±0,6° ≈ 60 km) puis vraie distance
        candidates = Commune.objects.select_related("wilaya").filter(
            wilaya__is_active=True,
            latitude__range=(lat - 0.6, lat + 0.6),
            longitude__range=(lng - 0.6, lng + 0.6),
        )
        best, best_km = None, None
        for c in candidates:
            km = haversine_km(lat, lng, c.latitude, c.longitude)
            if km is not None and (best_km is None or km < best_km):
                best, best_km = c, km
        if best is None or best_km > MAX_NEAREST_KM:
            return Response(
                {"detail": "Aucune commune couverte près de cette position.", "code": "too_far"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(dict(self.get_serializer(best).data, distance_km=best_km))


class AddressViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = AddressSerializer

    def get_queryset(self):
        return (
            Address.objects.filter(user=self.request.user)
            .select_related("wilaya", "commune")
            .order_by("-is_default", "-created_at")
        )
