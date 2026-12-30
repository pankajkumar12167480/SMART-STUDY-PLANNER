"""URL routes for Exam and Marks Management."""
from django.urls import path

from apps.exams.views import (
    ExamCreateView,
    ExamDeleteView,
    ExamListView,
    ExamResultUpsertView,
    ExamUpdateView,
)

app_name = "exams"

urlpatterns = [
    path("", ExamListView.as_view(), name="list"),
    path("create/", ExamCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", ExamUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", ExamDeleteView.as_view(), name="delete"),
    path("<int:pk>/result/", ExamResultUpsertView.as_view(), name="result"),
]
