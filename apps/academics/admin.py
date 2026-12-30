"""Django Admin registration for Subject and SyllabusTopic."""
from django.contrib import admin

from apps.academics.models import Subject, SyllabusTopic


class SyllabusTopicInline(admin.TabularInline):
    model = SyllabusTopic
    extra = 0


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "student", "credits", "target_percentage", "is_archived")
    list_filter = ("is_archived",)
    search_fields = ("name", "code", "student__username")
    inlines = (SyllabusTopicInline,)
