"""URL routes for authentication and student profile management."""
from django.urls import path
from django.views.generic import RedirectView

from apps.accounts.views import (
    ProfileDetailView,
    ProfileUpdateView,
    RegisterView,
    StudentLoginView,
    StudentLogoutView,
    StudentPasswordChangeView,
)

app_name = "accounts"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="accounts:profile", permanent=False), name="index"),
    path("login/", StudentLoginView.as_view(), name="login"),
    path("logout/", StudentLogoutView.as_view(), name="logout"),
    path("register/", RegisterView.as_view(), name="register"),
    path("profile/", ProfileDetailView.as_view(), name="profile"),
    path("profile/edit/", ProfileUpdateView.as_view(), name="profile_edit"),
    path("password-change/", StudentPasswordChangeView.as_view(), name="password_change"),
]
