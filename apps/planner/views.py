"""Views for Daily/Weekly Study Planner and Study Goals."""
from datetime import date, timedelta
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from apps.core.mixins import FeedbackMessageMixin, StudentFormMixin, StudentOwnershipMixin, safe_redirect
from apps.planner.forms import StudyBlockForm, StudyGoalForm
from apps.planner.models import StudyBlock, StudyGoal
from apps.planner.services import compute_goal_progress


def parse_date_param(raw_value, fallback):
    """Parse YYYY-MM-DD query param safely, returning fallback on invalid input."""
    if not raw_value:
        return fallback
    try:
        return date.fromisoformat(raw_value)
    except ValueError:
        return fallback


class DailyPlannerView(StudentOwnershipMixin, TemplateView):
    """Display time-blocked study sessions for a chosen day."""

    template_name = "planner/daily_planner.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        selected_date = parse_date_param(self.request.GET.get("date"), today)

        blocks = (
            StudyBlock.objects.filter(student=self.request.user, scheduled_date=selected_date)
            .select_related("subject", "task")
            .order_by("start_time")
        )
        total_planned_minutes = sum(b.duration_minutes for b in blocks)
        completed_minutes = sum(b.duration_minutes for b in blocks if b.status == "completed")

        context.update(
            {
                "selected_date": selected_date,
                "prev_date": selected_date - timedelta(days=1),
                "next_date": selected_date + timedelta(days=1),
                "today": today,
                "blocks": blocks,
                "total_planned_minutes": total_planned_minutes,
                "completed_minutes": completed_minutes,
            }
        )
        return context


class WeeklyPlannerView(StudentOwnershipMixin, TemplateView):
    """Display Monday-to-Sunday weekly grid of scheduled study blocks."""

    template_name = "planner/weekly_planner.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        anchor_date = parse_date_param(self.request.GET.get("week_start"), today)
        week_start = anchor_date - timedelta(days=anchor_date.weekday())
        week_end = week_start + timedelta(days=6)

        blocks = (
            StudyBlock.objects.filter(
                student=self.request.user,
                scheduled_date__range=(week_start, week_end),
            )
            .select_related("subject", "task")
            .order_by("scheduled_date", "start_time")
        )

        days = []
        for offset in range(7):
            current_day = week_start + timedelta(days=offset)
            day_blocks = [b for b in blocks if b.scheduled_date == current_day]
            days.append(
                {
                    "date": current_day,
                    "is_today": current_day == today,
                    "blocks": day_blocks,
                    "total_minutes": sum(b.duration_minutes for b in day_blocks),
                }
            )

        context.update(
            {
                "week_start": week_start,
                "week_end": week_end,
                "prev_week": week_start - timedelta(days=7),
                "next_week": week_start + timedelta(days=7),
                "days": days,
            }
        )
        return context


class StudyBlockCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Create a scheduled StudyBlock."""

    model = StudyBlock
    form_class = StudyBlockForm
    template_name = "planner/block_form.html"
    success_message = "Study block scheduled."

    def get_initial(self):
        initial = super().get_initial()
        if self.request.GET.get("date"):
            initial["scheduled_date"] = parse_date_param(
                self.request.GET.get("date"), timezone.localdate()
            )
        else:
            initial["scheduled_date"] = timezone.localdate()
        return initial

    def get_success_url(self):
        return f"{reverse_lazy('planner:daily')}?date={self.object.scheduled_date.isoformat()}"


class StudyBlockUpdateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, UpdateView):
    """Edit an existing StudyBlock."""

    model = StudyBlock
    form_class = StudyBlockForm
    template_name = "planner/block_form.html"
    success_message = "Study block updated."

    def get_success_url(self):
        return f"{reverse_lazy('planner:daily')}?date={self.object.scheduled_date.isoformat()}"


class StudyBlockDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned StudyBlock via POST."""

    def post(self, request, pk):
        block = get_object_or_404(StudyBlock, pk=pk, student=request.user)
        scheduled_date = block.scheduled_date.isoformat()
        block.delete()
        messages.success(request, "Study block removed from schedule.")
        return redirect(f"{reverse_lazy('planner:daily')}?date={scheduled_date}")


class StudyBlockStatusUpdateView(StudentOwnershipMixin, View):
    """Update a StudyBlock's status via POST."""

    def post(self, request, pk):
        block = get_object_or_404(StudyBlock, pk=pk, student=request.user)
        new_status = request.POST.get("status")
        if new_status in dict(StudyBlock.STATUS_CHOICES):
            block.status = new_status
        else:
            block.status = "completed" if block.status != "completed" else "planned"
        block.save(update_fields=["status", "updated_at"])
        messages.success(request, f"'{block.title}' marked as {block.get_status_display()}.")
        return safe_redirect(request, "planner:daily")


class StudyGoalListView(StudentOwnershipMixin, ListView):
    """List student StudyGoals with live ORM-computed progress."""

    model = StudyGoal
    template_name = "planner/goal_list.html"
    context_object_name = "goals"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["goal_cards"] = [compute_goal_progress(g) for g in context["goals"]]
        return context


class StudyGoalCreateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView):
    """Create a StudyGoal."""

    model = StudyGoal
    form_class = StudyGoalForm
    template_name = "planner/goal_form.html"
    success_url = reverse_lazy("planner:goals")
    success_message = "Study goal created."


class StudyGoalUpdateView(StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, UpdateView):
    """Edit an existing StudyGoal."""

    model = StudyGoal
    form_class = StudyGoalForm
    template_name = "planner/goal_form.html"
    success_url = reverse_lazy("planner:goals")
    success_message = "Study goal updated."


class StudyGoalDeleteView(StudentOwnershipMixin, View):
    """Delete a StudyGoal via POST."""

    def post(self, request, pk):
        goal = get_object_or_404(StudyGoal, pk=pk, student=request.user)
        goal.delete()
        messages.success(request, "Study goal deleted.")
        return redirect("planner:goals")
