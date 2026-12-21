from django.contrib import admin

from django.utils.html import format_html

from .files import message_photo_path
from .models import (
    AuditLog,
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


@admin.register(SuspiciousEvent)
class SuspiciousEventAdmin(admin.ModelAdmin):
    """Comportements suspects : absences, annulations répétées, « client absent » contesté, faux avis."""

    list_display = ("created_at", "kind", "provider", "client", "mission", "resolved")
    list_filter = ("resolved", "kind")
    search_fields = ("provider__phone", "provider__full_name", "client__phone", "details")
    readonly_fields = ("kind", "provider", "client", "mission", "details", "created_at")
    fields = ("kind", "provider", "client", "mission", "details", "created_at", "resolved", "admin_note")
    actions = ["mark_resolved"]

    @admin.action(description="Marquer comme traité")
    def mark_resolved(self, request, queryset):
        queryset.update(resolved=True)

    def has_add_permission(self, request):
        return False


class RequestPhotoInline(admin.TabularInline):
    model = RequestPhoto
    extra = 0


class QuoteInline(admin.TabularInline):
    model = Quote
    extra = 0
    fields = ("provider", "amount", "lead_time_days", "status", "valid_until")
    readonly_fields = ("created_at",)


class RequestDispatchInline(admin.TabularInline):
    """À quels bricoleurs (les plus proches) la demande a été envoyée, et quand."""

    model = RequestDispatch
    extra = 0
    can_delete = False
    fields = ("provider", "wave", "distance_km", "sent_at")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "category", "client", "commune", "urgency", "status", "published_at", "expires_at")
    list_filter = ("status", "urgency", "wilaya", "category")
    search_fields = ("title", "description", "client__phone", "client__full_name")
    autocomplete_fields = ("client", "category", "address", "wilaya", "commune")
    date_hierarchy = "created_at"
    inlines = [RequestDispatchInline, RequestPhotoInline, QuoteInline]


@admin.register(Quote)
class QuoteAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "provider", "amount", "lead_time_days", "status", "valid_until", "created_at")
    list_filter = ("status",)
    search_fields = ("request__title", "provider__phone", "provider__full_name")
    autocomplete_fields = ("request", "provider")


class MissionPhotoInline(admin.TabularInline):
    model = MissionPhoto
    extra = 0


@admin.register(Mission)
class MissionAdmin(admin.ModelAdmin):
    list_display = (
        "id", "request", "provider", "status", "scheduled_at", "arrived_at", "client_says_came",
        "client_says_done", "work_auto_confirmed_at", "amount_due", "paid_at",
    )
    # « Selon le client, l'artisan est venu : Non » = absences signalées à vérifier
    list_filter = ("status", "client_says_came", "client_says_done", "payment_method")
    search_fields = ("request__title", "provider__phone", "provider__full_name")
    autocomplete_fields = ("request", "quote", "provider")
    inlines = [MissionPhotoInline]


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("sender", "type", "body", "was_filtered", "flagged", "created_at")
    readonly_fields = ("created_at",)


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "client", "provider", "is_locked", "last_message_at")
    list_filter = ("is_locked",)
    search_fields = ("request__title", "client__phone", "provider__phone")
    autocomplete_fields = ("request", "client", "provider")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "conversation", "sender", "type", "was_filtered", "flagged", "read_at", "created_at")
    list_filter = ("type", "flagged", "was_filtered")
    search_fields = ("body", "conversation__request__title", "sender__phone")
    exclude = ("attachment",)
    readonly_fields = ("photo",)

    @admin.display(description="Photo")
    def photo(self, obj):
        if not obj.pk or not obj.attachment:
            return "—"
        return format_html('<a href="{0}" target="_blank" rel="noopener">🔒 Ouvrir la photo</a>', message_photo_path(obj))


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "target", "author", "rating", "moderation_status", "created_at")
    list_filter = ("rating", "moderation_status")
    search_fields = ("comment", "target__phone", "author__phone")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "recipient", "type", "title", "channel", "is_read", "created_at")
    list_filter = ("type", "channel", "is_read")
    search_fields = ("title", "body", "recipient__phone")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "target_type", "target_id", "ip")
    list_filter = ("action", "target_type")
    search_fields = ("action", "target_id", "actor__phone")
    readonly_fields = ("actor", "action", "target_type", "target_id", "changes", "ip", "created_at")

    def has_add_permission(self, request):
        return False
