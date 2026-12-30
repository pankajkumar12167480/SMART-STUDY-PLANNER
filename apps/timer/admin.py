"""Django Admin registration for Timer, ActiveStudyTimer, and StudySession."""
from django.contrib import admin

from apps.timer.models import ActiveStudyTimer, PomodoroPreference, StudySession


@admin.register(PomodoroPreference)
class PomodoroPreferenceAdmin(admin.ModelAdmin):
    list_display = ("student", "focus_minutes", "short_break_minutes", "long_break_minutes")


@admin.register(ActiveStudyTimer)
class ActiveStudyTimerAdmin(admin.ModelAdmin):
    list_display = ("student", "timer_mode", "status", "subject", "started_at")
    list_filter = ("timer_mode", "status")


@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ("student", "subject", "mode", "duration_minutes", "started_at")
    list_filter = ("mode", "started_at")
    search_fields = ("student__username", "subject__name")
