"""Django Admin registration for Achievements."""
from django.contrib import admin

from apps.achievements.models import Badge, StudentBadge, StudyStreak


@admin.register(StudyStreak)
class StudyStreakAdmin(admin.ModelAdmin):
    list_display = ("student", "current_streak", "longest_streak", "last_study_date")


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "rule_type", "threshold")


@admin.register(StudentBadge)
class StudentBadgeAdmin(admin.ModelAdmin):
    list_display = ("student", "badge", "earned_at")
