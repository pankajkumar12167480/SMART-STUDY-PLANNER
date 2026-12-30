"""Views for student authentication, registration, and profile management."""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, TemplateView

from apps.accounts.forms import (
    StudentLoginForm,
    StudentPasswordChangeForm,
    StudentProfileForm,
    StudentRegistrationForm,
    UserAccountUpdateForm,
)
from apps.accounts.models import StudentProfile


class RegisterView(CreateView):
    """Handle student account creation and immediate onboarding sign-in."""

    form_class = StudentRegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("dashboard:index")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("dashboard:index")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user, backend="apps.accounts.backends.EmailOrUsernameBackend")
        messages.success(
            self.request,
            f"Welcome, {user.full_name}! Your study workspace is ready.",
        )
        return redirect(self.success_url)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below to create your account.")
        return super().form_invalid(form)


class StudentLoginView(LoginView):
    """Authenticate student with username or email and handle remember-me sessions."""

    form_class = StudentLoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        remember_me = form.cleaned_data.get("remember_me")
        response = super().form_valid(form)
        if not remember_me:
            self.request.session.set_expiry(0)
        messages.success(self.request, f"Welcome back, {self.request.user.full_name}!")
        return response

    def form_invalid(self, form):
        messages.error(self.request, "Invalid credentials. Check your username/email and password.")
        return super().form_invalid(form)


class StudentLogoutView(LogoutView):
    """Sign out the student via POST and display confirmation feedback."""

    next_page = reverse_lazy("accounts:login")

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST" and request.user.is_authenticated:
            messages.info(request, "You have been signed out safely.")
        return super().dispatch(request, *args, **kwargs)


class ProfileDetailView(LoginRequiredMixin, TemplateView):
    """Display the authenticated student's profile and academic settings."""

    template_name = "accounts/profile_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        context["profile"] = profile
        return context


class ProfileUpdateView(LoginRequiredMixin, View):
    """Edit both core User account details and StudentProfile atomically."""

    template_name = "accounts/profile_edit.html"

    def _get_profile(self, user):
        profile, _ = StudentProfile.objects.get_or_create(user=user)
        return profile

    def get(self, request):
        profile = self._get_profile(request.user)
        return render(
            request,
            self.template_name,
            {
                "user_form": UserAccountUpdateForm(instance=request.user),
                "profile_form": StudentProfileForm(instance=profile),
                "profile": profile,
            },
        )

    def post(self, request):
        profile = self._get_profile(request.user)
        user_form = UserAccountUpdateForm(request.POST, instance=request.user)
        profile_form = StudentProfileForm(request.POST, request.FILES, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            with transaction.atomic():
                user_form.save()
                profile_form.save()
            messages.success(request, "Your student profile has been updated.")
            return redirect("accounts:profile")

        messages.error(request, "Please correct the errors below before saving.")
        return render(
            request,
            self.template_name,
            {
                "user_form": user_form,
                "profile_form": profile_form,
                "profile": profile,
            },
        )


class StudentPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    """Allow an authenticated student to change their password securely."""

    form_class = StudentPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Your password has been changed successfully.")
        return super().form_valid(form)
