"""Django Admin registration for Exam and ExamResult."""
from django.contrib import admin

from apps.exams.models import Exam, ExamResult


class ExamResultInline(admin.StackedInline):
    model = ExamResult
    extra = 0


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "subject", "exam_type", "exam_date", "is_completed")
    list_filter = ("exam_type", "is_completed")
    search_fields = ("title", "student__username", "subject__name")
    inlines = (ExamResultInline,)
