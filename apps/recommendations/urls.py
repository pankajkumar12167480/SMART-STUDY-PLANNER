"""URL routes for Smart Study Recommendations."""
from django.urls import path

from apps.recommendations.views import (
    RecommendationCompleteView,
    RecommendationDismissView,
    RecommendationListView,
    RecommendationRefreshView,
)

app_name = "recommendations"

urlpatterns = [
    path("", RecommendationListView.as_view(), name="list"),
    path("refresh/", RecommendationRefreshView.as_view(), name="refresh"),
    path("<int:pk>/complete/", RecommendationCompleteView.as_view(), name="complete"),
    path("<int:pk>/dismiss/", RecommendationDismissView.as_view(), name="dismiss"),
]
