"""URL routes for Study Notes and Resources."""
from django.urls import path
from django.views.generic import RedirectView

from apps.resources.views import (
    NoteCreateView,
    NoteDeleteView,
    NoteDetailView,
    NoteListView,
    NotePinToggleView,
    NoteUpdateView,
    ResourceCreateView,
    ResourceDeleteView,
    ResourceListView,
)

app_name = "resources"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="resources:notes", permanent=False), name="index"),
    path("notes/", NoteListView.as_view(), name="notes"),
    path("notes/create/", NoteCreateView.as_view(), name="note_create"),
    path("notes/<int:pk>/", NoteDetailView.as_view(), name="note_detail"),
    path("notes/<int:pk>/edit/", NoteUpdateView.as_view(), name="note_edit"),
    path("notes/<int:pk>/delete/", NoteDeleteView.as_view(), name="note_delete"),
    path("notes/<int:pk>/pin/", NotePinToggleView.as_view(), name="note_pin"),
    path("files/", ResourceListView.as_view(), name="files"),
    path("files/create/", ResourceCreateView.as_view(), name="file_create"),
    path("files/<int:pk>/delete/", ResourceDeleteView.as_view(), name="file_delete"),
]
