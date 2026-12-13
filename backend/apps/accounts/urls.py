from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    ContactView,
    GuideVideoView,
    LogoutView,
    MeBecomeProviderView,
    MeClientTermsView,
    MeDeleteView,
    MeExportView,
    MePhotoView,
    MePrivacyView,
    MeProTermsView,
    MeView,
    OTPRequestView,
    OTPVerifyView,
    ProviderDocumentItemView,
    ProviderDocumentsView,
)

app_name = "accounts"

urlpatterns = [
    path("otp/request/", OTPRequestView.as_view(), name="otp-request"),
    path("otp/verify/", OTPVerifyView.as_view(), name="otp-verify"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    path("me/photo/", MePhotoView.as_view(), name="me-photo"),
    path("me/documents/", ProviderDocumentsView.as_view(), name="me-documents"),
    path("me/documents/<int:pk>/", ProviderDocumentItemView.as_view(), name="me-document"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("me/privacy/", MePrivacyView.as_view(), name="me-privacy"),
    path("me/pro-terms/", MeProTermsView.as_view(), name="me-pro-terms"),
    path("me/client-terms/", MeClientTermsView.as_view(), name="me-client-terms"),
    path("me/export/",MeExportView.as_view(), name="me-export"),
    path("me/become-provider/", MeBecomeProviderView.as_view(), name="me-become-provider"),
    path("me/delete/", MeDeleteView.as_view(), name="me-delete"),
    path("guide-videos/", GuideVideoView.as_view(), name="guide-videos"),
]
