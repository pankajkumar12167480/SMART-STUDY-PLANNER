"""Views and JSON endpoints for all 9 Performance Analytics metrics."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.views import View
from django.views.generic import TemplateView

from apps.analytics.services import (
    get_analytics_summary,
    get_daily_study_hours_series,
    get_exam_trends_series,
    get_monthly_study_hours_series,
    get_study_vs_marks_series,
    get_subject_distribution_series,
    get_task_completion_series,
    get_weekly_study_hours_series,
)


class AnalyticsDashboardView(LoginRequiredMixin, TemplateView):
    """Render the Performance Analytics page with live KPIs and Chart.js mounts."""

    template_name = "analytics/analytics_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = get_analytics_summary(self.request.user)
        return context


class StudyHoursChartAPIView(LoginRequiredMixin, View):
    """JSON feed for daily study hours bar chart (7, 14, or 30 days)."""

    def get(self, request):
        days_param = request.GET.get("days", "7")
        days = 30 if days_param == "30" else (14 if days_param == "14" else 7)
        return JsonResponse(get_daily_study_hours_series(request.user, days=days))


class WeeklyStudyHoursAPIView(LoginRequiredMixin, View):
    """JSON feed for weekly study hours and productivity trend chart."""

    def get(self, request):
        return JsonResponse(get_weekly_study_hours_series(request.user, weeks=8))


class MonthlyStudyHoursAPIView(LoginRequiredMixin, View):
    """JSON feed for monthly study hours chart across the last 6 months."""

    def get(self, request):
        return JsonResponse(get_monthly_study_hours_series(request.user, months=6))


class SubjectDistributionAPIView(LoginRequiredMixin, View):
    """JSON feed for subject-wise study time doughnut chart."""

    def get(self, request):
        return JsonResponse(get_subject_distribution_series(request.user))


class TaskCompletionAPIView(LoginRequiredMixin, View):
    """JSON feed for task status breakdown and completion percentage."""

    def get(self, request):
        return JsonResponse(get_task_completion_series(request.user))


class ExamTrendsAPIView(LoginRequiredMixin, View):
    """JSON feed for chronological exam score line chart."""

    def get(self, request):
        return JsonResponse(get_exam_trends_series(request.user))


class StudyVsMarksAPIView(LoginRequiredMixin, View):
    """JSON feed comparing study hours against average marks per subject."""

    def get(self, request):
        return JsonResponse(get_study_vs_marks_series(request.user))
