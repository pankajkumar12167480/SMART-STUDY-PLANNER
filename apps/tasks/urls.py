"""URL routes for Task and Assignment management."""
from django.urls import path

from apps.tasks.views import (
    TaskCreateView,
    TaskDeleteView,
    TaskListView,
    TaskToggleStatusView,
    TaskUpdateView,
)

app_name = "tasks"

urlpatterns = [
    path("", TaskListView.as_view(), name="list"),
    path("create/", TaskCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", TaskUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", TaskDeleteView.as_view(), name="delete"),
    path("<int:pk>/toggle/", TaskToggleStatusView.as_view(), name="toggle"),
]
