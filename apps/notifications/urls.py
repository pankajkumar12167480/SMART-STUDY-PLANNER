"""URL routes for Notifications and Reminders."""
from django.urls import path

from apps.notifications.views import (
    NotificationDeleteView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
)

app_name = "notifications"

urlpatterns = [
    path("", NotificationListView.as_view(), name="list"),
    path("mark-read/<int:pk>/", NotificationMarkReadView.as_view(), name="mark_read"),
    path("mark-all-read/", NotificationMarkAllReadView.as_view(), name="mark_all_read"),
    path("delete/<int:pk>/", NotificationDeleteView.as_view(), name="delete"),
]
