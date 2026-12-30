"""URL routes for Study Streaks and Achievements."""
from django.urls import path

from apps.achievements.views import AchievementListView

app_name = "achievements"

urlpatterns = [
    path("", AchievementListView.as_view(), name="list"),
]
