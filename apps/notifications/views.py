"""Views for the student Notification Center and read-state updates."""
from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import ListView

from apps.core.mixins import StudentOwnershipMixin
from apps.notifications.models import Notification
from apps.notifications.services import sync_student_reminders


class NotificationListView(StudentOwnershipMixin, ListView):
    """Display notifications with All/Unread filtering and automatic reminder sync."""

    model = Notification
    template_name = "notifications/notification_list.html"
    context_object_name = "notifications"
    paginate_by = 15

    def get_queryset(self):
        sync_student_reminders(self.request.user)
        qs = super().get_queryset()
        if self.request.GET.get("filter") == "unread":
            qs = qs.filter(is_read=False)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_items = Notification.objects.filter(student=self.request.user)
        context["unread_count"] = all_items.filter(is_read=False).count()
        context["filter_mode"] = self.request.GET.get("filter", "all")
        return context


class NotificationMarkReadView(StudentOwnershipMixin, View):
    """Mark a single notification as read via POST."""

    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk, student=request.user)
        if not notif.is_read:
            notif.is_read = True
            notif.read_at = timezone.now()
            notif.save(update_fields=["is_read", "read_at", "updated_at"])

        if "application/json" in request.headers.get("Accept", ""):
            return JsonResponse({"status": "ok", "id": notif.pk})
        return redirect("notifications:list")


class NotificationMarkAllReadView(StudentOwnershipMixin, View):
    """Mark all unread notifications for the logged-in student as read via POST."""

    def post(self, request):
        updated = Notification.objects.filter(student=request.user, is_read=False).update(
            is_read=True,
            read_at=timezone.now(),
        )
        if "application/json" in request.headers.get("Accept", ""):
            return JsonResponse({"status": "ok", "marked_count": updated})
        messages.success(request, "All notifications marked as read.")
        return redirect("notifications:list")


class NotificationDeleteView(StudentOwnershipMixin, View):
    """Delete a single student-owned notification via POST."""

    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk, student=request.user)
        notif.delete()
        messages.info(request, "Notification dismissed.")
        return redirect("notifications:list")
