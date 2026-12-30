"""Reusable view and form mixins enforcing authentication and record ownership."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme


def safe_redirect(request, fallback_url_name, *args, **kwargs):
    """Redirect to a validated same-host 'next' or HTTP_REFERER URL, else fallback."""
    candidate = request.POST.get("next") or request.META.get("HTTP_REFERER")
    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(candidate)
    return redirect(fallback_url_name, *args, **kwargs)


class StudentOwnershipMixin(LoginRequiredMixin):
    """Restrict queryset access strictly to records owned by the logged-in student."""

    owner_field = "student"

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(**{self.owner_field: self.request.user})


class StudentFormMixin:
    """Inject the authenticated user into form kwargs and assign ownership on save."""

    owner_field = "student"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["student"] = self.request.user
        return kwargs

    def form_valid(self, form):
        setattr(form.instance, self.owner_field, self.request.user)
        return super().form_valid(form)


class StudentScopedModelFormMixin:
    """Base mixin for ModelForms that filter user-owned foreign key choices."""

    user_scoped_fields = {}

    def __init__(self, *args, student=None, **kwargs):
        self.student = student
        super().__init__(*args, **kwargs)
        if student is not None:
            for field_name, lookup in self.user_scoped_fields.items():
                if field_name in self.fields and hasattr(self.fields[field_name], "queryset"):
                    self.fields[field_name].queryset = self.fields[field_name].queryset.filter(
                        **{lookup: student}
                    )


class FeedbackMessageMixin:
    """Provide consistent Django flash messages on form success and errors."""

    success_message = ""
    error_message = "Please review the highlighted fields and try again."

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.success_message:
            messages.success(self.request, self.success_message)
        return response

    def form_invalid(self, form):
        if self.error_message:
            messages.error(self.request, self.error_message)
        return super().form_invalid(form)
