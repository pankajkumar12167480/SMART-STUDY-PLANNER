"""Django Admin registration for Task."""
from django.contrib import admin

from apps.tasks.models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "subject", "priority", "status", "due_date")
    list_filter = ("status", "priority", "task_type")
    search_fields = ("title", "student__username", "subject__name")
