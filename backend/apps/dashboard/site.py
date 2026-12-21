import re
from datetime import timedelta

from django.contrib.admin import AdminSite
from django.http import HttpResponse
from django.utils import timezone

from .stats import build_dashboard


LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_MAX_PAIR = 5  # même compte depuis la même connexion
LOGIN_MAX_IP = 20  # une connexion qui essaie plusieurs comptes
LOGIN_MAX_USER = 30  # un compte attaqué depuis plusieurs connexions


def _client_ip(request):
    # derrière Caddy, la dernière adresse de X-Forwarded-For est celle qu'il a vue lui-même
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[-1].strip()
    return (forwarded or request.META.get("REMOTE_ADDR") or "")[:45]


def _username_key(raw):
    # 0555…, +213555… et 213555… désignent le même compte
    digits = re.sub(r"\D", "", raw)
    return digits[-9:] if len(digits) >= 9 else raw.strip().lower()[:64]


class TTBAdminSite(AdminSite):
    site_header = "BRICOOL — Administration"
    site_title = "BRICOOL Admin"
    index_title = "Tableau de bord"
    index_template = "admin/ttb_dashboard.html"

    def login(self, request, extra_context=None):
        """Connexion à l'admin, avec un nombre d'essais limité (mots de passe devinés par un robot)."""
        if request.method != "POST":
            return super().login(request, extra_context)
        from apps.accounts.models import AdminLoginFailure

        user, ip = _username_key(request.POST.get("username", "")), _client_ip(request)
        AdminLoginFailure.objects.filter(created_at__lt=timezone.now() - timedelta(days=1)).delete()
        recent = AdminLoginFailure.objects.filter(created_at__gte=timezone.now() - LOGIN_WINDOW)
        if (
            recent.filter(username=user, ip=ip).count() >= LOGIN_MAX_PAIR
            or recent.filter(ip=ip).count() >= LOGIN_MAX_IP
            or recent.filter(username=user).count() >= LOGIN_MAX_USER
        ):
            return HttpResponse(
                "Trop d'essais de connexion. Attendez 15 minutes, puis réessayez.",
                status=429, content_type="text/plain; charset=utf-8",
            )
        response = super().login(request, extra_context)
        if response.status_code == 302:
            AdminLoginFailure.objects.filter(username=user, ip=ip).delete()
        else:
            AdminLoginFailure.objects.create(username=user, ip=ip)
        return response

    def index(self, request, extra_context=None):
        context = build_dashboard()
        context.update(extra_context or {})
        return super().index(request, extra_context=context)
