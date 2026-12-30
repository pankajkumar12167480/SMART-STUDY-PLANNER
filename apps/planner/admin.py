"""Django Admin registration for StudyBlock and StudyGoal."""
from django.contrib import admin

from apps.planner.models import StudyBlock, StudyGoal


@admin.register(StudyBlock)
class StudyBlockAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "subject", "scheduled_date", "start_time", "end_time", "status")
    list_filter = ("status", "scheduled_date")
    search_fields = ("title", "student__username", "subject__name")


@admin.register(StudyGoal)
class StudyGoalAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "goal_type", "target_value", "start_date", "end_date", "is_active")
    list_filter = ("goal_type", "is_active")
    search_fields = ("title", "student__username")
