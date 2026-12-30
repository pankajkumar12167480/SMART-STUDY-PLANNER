"""Views for Smart Study Recommendations with status filtering and complete/dismiss actions."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views import View
from django.views.generic import ListView

from apps.core.mixins import StudentOwnershipMixin, safe_redirect
from apps.recommendations.models import StudyRecommendation
from apps.recommendations.services import generate_recommendations_for_student


class RecommendationListView(StudentOwnershipMixin, ListView):
    """Display personalized recommendations with Active/Completed/Dismissed tabs."""

    model = StudyRecommendation
    template_name = "recommendations/recommendation_list.html"
    context_object_name = "recommendations"

    def get_queryset(self):
        generate_recommendations_for_student(self.request.user)
        status_filter = self.request.GET.get("status", "active")
        qs = super().get_queryset().select_related("subject")
        if status_filter in dict(StudyRecommendation.STATUS_CHOICES):
            qs = qs.filter(status=status_filter)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_recs = StudyRecommendation.objects.filter(student=self.request.user)
        context.update(
            {
                "selected_status": self.request.GET.get("status", "active"),
                "active_count": all_recs.filter(status="active").count(),
                "completed_count": all_recs.filter(status="completed").count(),
                "dismissed_count": all_recs.filter(status="dismissed").count(),
            }
        )
        return context


class RecommendationRefreshView(StudentOwnershipMixin, View):
    """Re-evaluate student metrics and refresh active recommendations via POST."""

    def post(self, request):
        generate_recommendations_for_student(request.user, force_refresh=True)
        messages.success(request, "Smart study recommendations refreshed from your latest academic records.")
        return redirect("recommendations:list")


class RecommendationCompleteView(StudentOwnershipMixin, View):
    """Mark a student-owned recommendation as completed via POST."""

    def post(self, request, pk):
        rec = get_object_or_404(StudyRecommendation, pk=pk, student=request.user)
        rec.status = "completed"
        rec.acted_at = timezone.now()
        rec.save(update_fields=["status", "acted_at", "updated_at"])
        messages.success(request, f"Completed recommendation: '{rec.title}'.")
        return safe_redirect(request, "recommendations:list")


class RecommendationDismissView(StudentOwnershipMixin, View):
    """Mark a student-owned recommendation as dismissed via POST."""

    def post(self, request, pk):
        rec = get_object_or_404(StudyRecommendation, pk=pk, student=request.user)
        rec.status = "dismissed"
        rec.acted_at = timezone.now()
        rec.save(update_fields=["status", "acted_at", "updated_at"])
        messages.info(request, f"Dismissed recommendation: '{rec.title}'.")
        return safe_redirect(request, "recommendations:list")
