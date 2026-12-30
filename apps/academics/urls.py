"""URL routes for Subject and SyllabusTopic management."""
from django.urls import path

from apps.academics.views import (
    SubjectCreateView,
    SubjectDeleteView,
    SubjectDetailView,
    SubjectListView,
    SubjectUpdateView,
    SyllabusTopicCreateView,
    SyllabusTopicDeleteView,
    SyllabusTopicToggleView,
)

app_name = "academics"

urlpatterns = [
    path("", SubjectListView.as_view(), name="list"),
    path("create/", SubjectCreateView.as_view(), name="create"),
    path("<int:pk>/", SubjectDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", SubjectUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", SubjectDeleteView.as_view(), name="delete"),
    path("<int:pk>/topics/add/", SyllabusTopicCreateView.as_view(), name="topic_add"),
    path("topics/<int:topic_id>/toggle/", SyllabusTopicToggleView.as_view(), name="topic_toggle"),
    path("topics/<int:topic_id>/delete/", SyllabusTopicDeleteView.as_view(), name="topic_delete"),
]
