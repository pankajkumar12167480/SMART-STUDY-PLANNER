"""Django Admin registration for StudyRecommendation."""
from django.contrib import admin

from apps.recommendations.models import StudyRecommendation


@admin.register(StudyRecommendation)
class StudyRecommendationAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "student",
        "priority_level",
        "reason_code",
        "priority_score",
        "status",
        "generated_for_date",
    )
    list_filter = ("priority_level", "reason_code", "status")
    search_fields = ("title", "explanation", "student__username")
