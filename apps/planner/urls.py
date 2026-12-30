"""URL routes for Daily/Weekly Study Planner and Study Goals."""
from django.urls import path
from django.views.generic import RedirectView

from apps.planner.views import (
    DailyPlannerView,
    StudyBlockCreateView,
    StudyBlockDeleteView,
    StudyBlockStatusUpdateView,
    StudyBlockUpdateView,
    StudyGoalCreateView,
    StudyGoalDeleteView,
    StudyGoalListView,
    StudyGoalUpdateView,
    WeeklyPlannerView,
)

app_name = "planner"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="planner:daily", permanent=False), name="index"),
    path("daily/", DailyPlannerView.as_view(), name="daily"),
    path("weekly/", WeeklyPlannerView.as_view(), name="weekly"),
    path("blocks/create/", StudyBlockCreateView.as_view(), name="block_create"),
    path("blocks/<int:pk>/edit/", StudyBlockUpdateView.as_view(), name="block_edit"),
    path("blocks/<int:pk>/delete/", StudyBlockDeleteView.as_view(), name="block_delete"),
    path("blocks/<int:pk>/status/", StudyBlockStatusUpdateView.as_view(), name="block_status"),
    path("goals/", StudyGoalListView.as_view(), name="goals"),
    path("goals/create/", StudyGoalCreateView.as_view(), name="goal_create"),
    path("goals/<int:pk>/edit/", StudyGoalUpdateView.as_view(), name="goal_edit"),
    path("goals/<int:pk>/delete/", StudyGoalDeleteView.as_view(), name="goal_delete"),
]
