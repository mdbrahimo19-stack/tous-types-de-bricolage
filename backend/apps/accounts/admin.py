from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from apps.marketplace.models import AuditLog

from . import verification
from .models import (
    ClientProfile, ContactMessage, DailyVisit, DeviceToken, GuideVideo, InboundVerification, PhoneOTP,
    PortfolioPhoto, ProviderDocument, ProviderProfile, SiteText, User,
)


@admin.register(GuideVideo)
class GuideVideoAdmin(admin.ModelAdmin):
    """Vidéos « Comment ça marche ? » de l'app : une par espace (client / professionnel) et par langue.
    Pour changer une vidéo (ex. version avec une vraie voix) : ouvrir la ligne et choisir le nouveau fichier MP4."""

    list_display = ("__str__", "title", "is_active", "updated_at", "watch")
    list_filter = ("audience", "language", "is_active")
    list_editable = ("is_active",)

    @admin.display(description="Voir")
    def watch(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">▶ Regarder</a>', obj.file.url) if obj.file else "—"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("-date_joined",)
    list_display = ("phone", "full_name", "is_client", "is_provider", "phone_verified", "is_active", "date_joined")
    list_filter = ("is_client", "is_provider", "phone_verified", "is_active", "is_staff")
    search_fields = ("phone", "full_name", "email")
    readonly_fields = ("date_joined", "last_login", "last_seen_at")
    actions = ("logout_everywhere",)

    @admin.action(description="Déconnecter tous les appareils (téléphone volé ou perdu)")
    def logout_everywhere(self, request, queryset):
        """Les connexions enregistrées ne marchent plus : un nouveau code SMS sera demandé partout.
        La connexion en cours peut encore durer jusqu'à 30 minutes (durée d'un jeton d'accès)."""
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

        count = 0
        for user in queryset:
            for token in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=token)
            DeviceToken.objects.filter(user=user).delete()  # plus de notifications sur l'ancien téléphone
            AuditLog.objects.create(actor=request.user, action="logout_everywhere", target_type="user", target_id=str(user.pk))
            count += 1
        self.message_user(request, f"{count} compte(s) déconnecté(s) de tous les appareils.")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Identité", {"fields": ("full_name", "email", "photo", "language")}),
        ("Rôles", {"fields": ("is_client", "is_provider", "phone_verified")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("date_joined", "last_login", "last_seen_at")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("phone", "password1", "password2", "is_staff", "is_superuser")}),
    )


class PortfolioPhotoInline(admin.TabularInline):
    """Réalisations publiées par l'artisan : l'équipe peut retirer une photo inappropriée."""

    model = PortfolioPhoto
    extra = 0
    fields = ("preview", "image", "caption", "created_at")
    readonly_fields = ("preview", "created_at")

    @admin.display(description="Aperçu")
    def preview(self, obj):
        if not obj.image:
            return "—"
        return format_html('<img src="{}" style="height:80px;border-radius:8px">', obj.image.url)


def _document_link(obj):
    if not obj.pk or not obj.file:
        return "Image effacée" if obj.pk else "—"
    url = reverse("admin:accounts_providerdocument_open", args=[obj.pk])
    return format_html('<a href="{}" target="_blank" rel="noopener">🔒 Ouvrir l\'image</a>', url)


class ProviderDocumentInline(admin.TabularInline):
    """Pièces envoyées par l'artisan : ouvrir l'image, choisir la décision, écrire la raison si refus."""

    model = ProviderDocument
    extra = 0
    can_delete = False
    fields = ("kind", "image", "status", "reject_reason", "created_at", "reviewed_at")
    readonly_fields = ("kind", "image", "created_at", "reviewed_at")

    @admin.display(description="Image")
    def image(self, obj):
        return _document_link(obj)

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ProviderDocument)
class ProviderDocumentAdmin(admin.ModelAdmin):
    """File d'attente des pièces à vérifier. Chaque ouverture d'image est notée dans le journal d'audit."""

    list_display = ("provider", "kind", "status", "created_at", "reviewed_at", "image")
    list_filter = ("status", "kind")
    search_fields = ("provider__user__phone", "provider__user__full_name")
    list_select_related = ("provider__user",)
    fields = ("provider", "kind", "image", "status", "reject_reason", "created_at", "reviewed_at")
    readonly_fields = ("provider", "kind", "image", "created_at", "reviewed_at")

    @admin.display(description="Image")
    def image(self, obj):
        return _document_link(obj)

    def has_add_permission(self, request):
        return False

    def get_urls(self):
        return [
            path("<int:pk>/image/", self.admin_site.admin_view(self.open_file),
                 name="accounts_providerdocument_open"),
            *super().get_urls(),
        ]

    def open_file(self, request, pk):
        doc = get_object_or_404(ProviderDocument, pk=pk)
        if not self.has_view_permission(request, doc):
            raise PermissionDenied
        if not doc.file:
            raise Http404("Image effacée.")
        AuditLog.objects.create(
            actor=request.user, action="document_opened", target_type="ProviderDocument", target_id=str(doc.pk),
            ip=request.META.get("REMOTE_ADDR") or None,
        )
        resp = FileResponse(doc.file.open("rb"), content_type="image/jpeg")
        resp["Cache-Control"] = "no-store, private"
        resp["X-Content-Type-Options"] = "nosniff"
        return resp

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if "status" in form.changed_data:
            verification.document_reviewed(obj)

    def delete_model(self, request, obj):
        verification.delete_document(obj)

    def delete_queryset(self, request, queryset):
        for doc in queryset:
            verification.delete_document(doc)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    """Messages reçus par « Nous contacter ». Écrire la réponse et enregistrer : la personne est prévenue."""

    list_display = ("created_at", "user", "topic", "short_body", "replied_at")
    list_filter = (("replied_at", admin.EmptyFieldListFilter), "topic")
    search_fields = ("user__phone", "user__full_name", "body")
    list_select_related = ("user",)
    fields = ("user", "topic", "body", "created_at", "reply", "replied_at")
    readonly_fields = ("user", "topic", "body", "created_at", "replied_at")

    @admin.display(description="Message")
    def short_body(self, obj):
        return obj.body[:80]

    def has_add_permission(self, request):
        return False

    def save_model(self, request, obj, form, change):
        answered = "reply" in form.changed_data and bool(obj.reply.strip())
        if answered:
            obj.replied_at = timezone.now()
        super().save_model(request, obj, form, change)
        if answered:
            from apps.marketplace.notifications import notify

            notify(obj.user, "contact_reply", "Réponse de BRICOOL", obj.reply[:250])


@admin.register(ProviderProfile)
class ProviderProfileAdmin(admin.ModelAdmin):
    inlines = (ProviderDocumentInline, PortfolioPhotoInline)
    list_display = ("user", "business_name", "legal_status", "verification_status", "rating_avg", "missions_count", "is_available")
    list_filter = ("verification_status", "legal_status", "is_available", "base_wilaya")
    search_fields = ("user__phone", "user__full_name", "business_name", "rc_number", "nif")
    autocomplete_fields = ("user", "base_wilaya")
    filter_horizontal = ("service_communes",)
    actions = ("approve_selected", "reject_selected")

    @admin.action(description="Valider les prestataires sélectionnés")
    def approve_selected(self, request, queryset):
        n = sum(verification.set_profile_status(p, ProviderProfile.Verification.APPROVED)
                for p in queryset.select_related("user"))
        self.message_user(request, f"{n} prestataire(s) validé(s) et prévenu(s).")

    @admin.action(description="Refuser les prestataires sélectionnés")
    def reject_selected(self, request, queryset):
        n = sum(verification.set_profile_status(p, ProviderProfile.Verification.REJECTED)
                for p in queryset.select_related("user"))
        self.message_user(request, f"{n} prestataire(s) refusé(s) et prévenu(s).")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "verification_status" in form.changed_data:
            verification.profile_reviewed(obj)

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)
        if formset.model is ProviderDocument:
            for doc, fields in formset.changed_objects:
                if "status" in fields:
                    verification.document_reviewed(doc)


@admin.register(SiteText)
class SiteTextAdmin(admin.ModelAdmin):
    """Textes du site vitrine (bricool.dz) : ce qui est rempli ici remplace le texte par défaut.
    Laisser vide = texte par défaut. « announcement » = bannière d'annonce en haut du site."""

    list_display = ("key", "fr", "ar", "en", "updated_at")
    search_fields = ("key", "fr", "ar", "en")

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "key":
            from django import forms

            from .views import _SITE_TEXT

            keys = ["announcement"] + sorted(k for k, v in _SITE_TEXT["fr"].items() if isinstance(v, str))
            labels = {"announcement": "announcement — bannière d'annonce (vide = cachée)"}
            choices = [(k, labels.get(k, f"{k} — « {_SITE_TEXT['fr'].get(k, '')[:60]} »")) for k in keys]
            return forms.ChoiceField(choices=choices, label="Texte à modifier")
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(DailyVisit)
class DailyVisitAdmin(admin.ModelAdmin):
    """Fréquentation : une ligne par personne, par jour et par application (lecture seule)."""

    list_display = ("day", "user", "app")
    list_filter = ("app", "day")
    search_fields = ("user__phone", "user__full_name")
    date_hierarchy = "day"
    list_select_related = ("user",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "reliability_score", "created_at")
    search_fields = ("user__phone", "user__full_name")


@admin.register(PhoneOTP)
class PhoneOTPAdmin(admin.ModelAdmin):
    list_display = ("phone", "purpose", "created_at", "expires_at", "consumed_at", "attempts")
    list_filter = ("purpose",)
    search_fields = ("phone",)
    readonly_fields = ("code_hash",)


@admin.register(InboundVerification)
class InboundVerificationAdmin(admin.ModelAdmin):
    list_display = ("phone", "purpose", "created_at", "verified_at", "consumed_at")
    list_filter = ("purpose",)
    search_fields = ("phone",)
    fields = readonly_fields = ("phone", "purpose", "created_at", "expires_at", "verified_at", "consumed_at")

    def has_add_permission(self, request):
        return False


@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "platform", "created_at", "last_used_at")
    search_fields = ("user__phone", "token")
