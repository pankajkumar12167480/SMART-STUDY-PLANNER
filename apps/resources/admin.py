"""Django Admin registration for StudyNote and StudyResource."""
from django.contrib import admin

from apps.resources.models import StudyNote, StudyResource


@admin.register(StudyNote)
class StudyNoteAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "subject", "is_pinned", "updated_at")
    list_filter = ("is_pinned",)
    search_fields = ("title", "content", "tags", "student__username")


@admin.register(StudyResource)
class StudyResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "subject", "resource_type", "created_at")
    list_filter = ("resource_type",)
    search_fields = ("title", "student__username")
