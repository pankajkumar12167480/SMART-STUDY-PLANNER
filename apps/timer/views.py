"""Views and persistent APIs for Pomodoro Timer and Study Time Tracking."""
import json
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView, UpdateView

from apps.academics.models import Subject
from apps.achievements.services import record_study_activity
from apps.core.mixins import FeedbackMessageMixin, StudentFormMixin, StudentOwnershipMixin
from apps.tasks.models import Task
from apps.timer.forms import PomodoroPreferenceForm, StudySessionForm
from apps.timer.models import ActiveStudyTimer, PomodoroPreference, StudySession
from apps.timer.services import get_target_seconds_for_mode, get_timer_study_totals


def _parse_json_body(request):
    """Parse JSON request body safely, returning dict or None."""
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
        return data if isinstance(data, dict) else None
    except (ValueError, UnicodeDecodeError):
        return None


class TimerWorkspaceView(LoginRequiredMixin, TemplateView):
    """Interactive Pomodoro & Study Timer workspace with persistent server state."""

    template_name = "timer/timer_workspace.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        prefs, _ = PomodoroPreference.objects.get_or_create(student=self.request.user)
        today = timezone.localdate()
        todays_sessions = (
            StudySession.objects.filter(
                student=self.request.user,
                started_at__date=today,
            )
            .select_related("subject", "task")
            .order_by("-started_at")
        )
        active_timer = (
            ActiveStudyTimer.objects.filter(student=self.request.user)
            .select_related("subject", "task")
            .first()
        )
        totals = get_timer_study_totals(self.request.user)

        context.update(
            {
                "prefs": prefs,
                "subjects": Subject.objects.filter(student=self.request.user, is_archived=False),
                "tasks": Task.objects.filter(student=self.request.user).exclude(status="completed"),
                "todays_sessions": todays_sessions[:8],
                "active_timer_json": active_timer.to_dict() if active_timer else None,
                "today_minutes": totals["daily_minutes"],
                "today_hours": totals["daily_hours"],
                "weekly_minutes": totals["weekly_minutes"],
                "weekly_hours": totals["weekly_hours"],
            }
        )
        return context


class TimerStatusAPIView(LoginRequiredMixin, View):
    """GET endpoint returning current persisted ActiveStudyTimer and daily/weekly totals."""

    def get(self, request):
        active_timer = (
            ActiveStudyTimer.objects.filter(student=request.user)
            .select_related("subject", "task")
            .first()
        )
        return JsonResponse(
            {
                "active_timer": active_timer.to_dict() if active_timer else None,
                "totals": get_timer_study_totals(request.user),
            }
        )


class TimerStartAPIView(LoginRequiredMixin, View):
    """POST endpoint starting a new study/break timer while preventing duplicates."""

    def post(self, request):
        payload = _parse_json_body(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON payload."}, status=400)

        timer_mode = payload.get("timer_mode", "focus")
        if timer_mode not in dict(ActiveStudyTimer.TIMER_MODE_CHOICES):
            return JsonResponse({"error": "Invalid timer mode."}, status=400)

        subject = None
        subject_id = payload.get("subject_id")
        subject_name = (payload.get("subject_name") or "").strip()[:120]

        if subject_id:
            subject = Subject.objects.filter(pk=subject_id, student=request.user).first()
        elif subject_name:
            subject = Subject.objects.filter(
                student=request.user, name__iexact=subject_name
            ).first()
            if not subject:
                subject = Subject.objects.create(student=request.user, name=subject_name)

        if timer_mode == "focus" and not subject:
            return JsonResponse(
                {"error": "Please enter or select a valid subject."}, status=400
            )

        task = None
        task_id = payload.get("task_id")
        if task_id:
            task = Task.objects.filter(pk=task_id, student=request.user).first()
            if not task:
                return JsonResponse({"error": "Selected task was not found."}, status=404)

        notes = (payload.get("notes") or "").strip()
        try:
            cycles_completed = max(0, int(payload.get("pomodoro_cycles_completed") or 0))
        except (TypeError, ValueError):
            return JsonResponse({"error": "Invalid cycle count."}, status=400)
        target_seconds = get_target_seconds_for_mode(request.user, timer_mode)
        now = timezone.now()

        try:
            with transaction.atomic():
                existing = ActiveStudyTimer.objects.select_for_update().filter(
                    student=request.user
                ).first()
                if existing:
                    return JsonResponse(
                        {
                            "error": "An active study timer is already running or paused. Stop or resume it first.",
                            "active_timer": existing.to_dict(now=now),
                        },
                        status=409,
                    )
                timer = ActiveStudyTimer.objects.create(
                    student=request.user,
                    subject=subject,
                    task=task,
                    timer_mode=timer_mode,
                    status="running",
                    target_duration_seconds=target_seconds,
                    started_at=now,
                    last_resumed_at=now,
                    accumulated_active_seconds=0,
                    pomodoro_cycles_completed=max(0, cycles_completed),
                    notes=notes,
                )
        except IntegrityError:
            existing = ActiveStudyTimer.objects.filter(student=request.user).first()
            return JsonResponse(
                {
                    "error": "Duplicate active session blocked.",
                    "active_timer": existing.to_dict(now=now) if existing else None,
                },
                status=409,
            )

        return JsonResponse(
            {
                "status": "started",
                "active_timer": timer.to_dict(now=now),
                "totals": get_timer_study_totals(request.user),
            },
            status=201,
        )


class TimerPauseAPIView(LoginRequiredMixin, View):
    """POST endpoint pausing the active timer and persisting elapsed active seconds."""

    def post(self, request):
        now = timezone.now()
        with transaction.atomic():
            timer = ActiveStudyTimer.objects.select_for_update().filter(
                student=request.user
            ).first()
            if not timer:
                return JsonResponse({"error": "No active timer found."}, status=404)
            if timer.status == "paused":
                return JsonResponse({"status": "paused", "active_timer": timer.to_dict(now=now)})

            timer.accumulated_active_seconds = timer.compute_elapsed_seconds(now=now)
            timer.status = "paused"
            timer.last_resumed_at = None
            timer.save(update_fields=["accumulated_active_seconds", "status", "last_resumed_at", "updated_at"])

        return JsonResponse({"status": "paused", "active_timer": timer.to_dict(now=now)})


class TimerResumeAPIView(LoginRequiredMixin, View):
    """POST endpoint resuming a paused active timer."""

    def post(self, request):
        now = timezone.now()
        with transaction.atomic():
            timer = ActiveStudyTimer.objects.select_for_update().filter(
                student=request.user
            ).first()
            if not timer:
                return JsonResponse({"error": "No active timer found."}, status=404)
            if timer.status == "running":
                return JsonResponse({"status": "running", "active_timer": timer.to_dict(now=now)})

            timer.status = "running"
            timer.last_resumed_at = now
            timer.save(update_fields=["status", "last_resumed_at", "updated_at"])

        return JsonResponse({"status": "running", "active_timer": timer.to_dict(now=now)})


class TimerStopAPIView(LoginRequiredMixin, View):
    """POST endpoint stopping the active timer and saving Focus sessions to StudySession."""

    def post(self, request):
        payload = _parse_json_body(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON payload."}, status=400)

        now = timezone.now()
        created_session = None
        new_badges = []
        streak_days = 0

        with transaction.atomic():
            timer = (
                ActiveStudyTimer.objects.select_for_update()
                .select_related("subject", "task")
                .filter(student=request.user)
                .first()
            )
            if not timer:
                return JsonResponse({"error": "No active timer to stop."}, status=404)

            elapsed_seconds = timer.compute_elapsed_seconds(now=now)
            notes = (payload.get("notes") if "notes" in payload else timer.notes) or ""
            notes = notes.strip()
            should_save = payload.get("save", True)

            if timer.timer_mode == "focus" and should_save and timer.subject_id:
                duration_minutes = max(1, min(720, round(elapsed_seconds / 60) or 1))
                created_session = StudySession.objects.create(
                    student=request.user,
                    subject=timer.subject,
                    task=timer.task,
                    mode="pomodoro",
                    started_at=timer.started_at,
                    ended_at=now,
                    duration_minutes=duration_minutes,
                    pomodoro_cycles=1,
                    notes=notes,
                )
                streak, badges = record_study_activity(
                    request.user,
                    timezone.localtime(timer.started_at).date(),
                )
                streak_days = streak.current_streak
                new_badges = [b.name for b in badges]

            completed_mode = timer.timer_mode
            prev_cycles = timer.pomodoro_cycles_completed + (1 if completed_mode == "focus" else 0)
            timer.delete()

        return JsonResponse(
            {
                "status": "stopped",
                "completed_mode": completed_mode,
                "elapsed_seconds": elapsed_seconds,
                "saved_session_id": created_session.pk if created_session else None,
                "saved_session": (
                    {
                        "subject_name": created_session.subject.name,
                        "duration_minutes": created_session.duration_minutes,
                        "started_at": timezone.localtime(created_session.started_at).strftime("%H:%M"),
                        "mode_display": created_session.get_mode_display(),
                    }
                    if created_session
                    else None
                ),
                "duration_minutes": created_session.duration_minutes if created_session else 0,
                "pomodoro_cycles_completed": prev_cycles,
                "current_streak": streak_days,
                "new_badges": new_badges,
                "totals": get_timer_study_totals(request.user),
            }
        )


class TimerDiscardAPIView(LoginRequiredMixin, View):
    """POST endpoint discarding an active timer without logging a StudySession."""

    def post(self, request):
        deleted_count, _ = ActiveStudyTimer.objects.filter(student=request.user).delete()
        if not deleted_count:
            return JsonResponse({"error": "No active timer found."}, status=404)
        return JsonResponse({"status": "discarded", "totals": get_timer_study_totals(request.user)})


class StudySessionListView(StudentOwnershipMixin, ListView):
    """Paginated history of all Pomodoro and manual study sessions."""

    model = StudySession
    template_name = "timer/session_list.html"
    context_object_name = "sessions"
    paginate_by = 12

    def get_queryset(self):
        qs = super().get_queryset().select_related("subject", "task")
        subject_id = self.request.GET.get("subject", "")
        mode = self.request.GET.get("mode", "")
        if subject_id.isdigit():
            qs = qs.filter(subject_id=int(subject_id))
        if mode in dict(StudySession.MODE_CHOICES):
            qs = qs.filter(mode=mode)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_sessions = StudySession.objects.filter(student=self.request.user)
        totals = get_timer_study_totals(self.request.user)
        context.update(
            {
                "subjects": Subject.objects.filter(student=self.request.user),
                "selected_subject": self.request.GET.get("subject", ""),
                "selected_mode": self.request.GET.get("mode", ""),
                "total_minutes": all_sessions.aggregate(total=Sum("duration_minutes"))["total"] or 0,
                "total_sessions": all_sessions.count(),
                "daily_minutes": totals["daily_minutes"],
                "weekly_minutes": totals["weekly_minutes"],
            }
        )
        params = self.request.GET.copy()
        params.pop("page", None)
        context["query_string"] = params.urlencode()
        return context


class ManualStudySessionCreateView(
    StudentOwnershipMixin, StudentFormMixin, FeedbackMessageMixin, CreateView
):
    """Log a completed study session manually and update streaks/badges."""

    model = StudySession
    form_class = StudySessionForm
    template_name = "timer/session_form.html"
    success_url = reverse_lazy("timer:sessions")
    success_message = "Study session logged successfully."

    def get_initial(self):
        initial = super().get_initial()
        initial["started_at"] = timezone.localtime(timezone.now()).strftime("%Y-%m-%dT%H:%M")
        return initial

    def form_valid(self, form):
        form.instance.student = self.request.user
        form.instance.mode = "manual"
        form.instance.ended_at = form.instance.started_at + timedelta(
            minutes=form.instance.duration_minutes
        )
        response = super().form_valid(form)
        _, badges = record_study_activity(
            self.request.user,
            timezone.localtime(self.object.started_at).date(),
        )
        for badge in badges:
            messages.success(self.request, f"Achievement unlocked: {badge.name}!")
        return response


class StudySessionDeleteView(StudentOwnershipMixin, View):
    """Delete a student-owned StudySession via POST."""

    def post(self, request, pk):
        session = get_object_or_404(StudySession, pk=pk, student=request.user)
        session.delete()
        messages.info(request, "Study session removed.")
        return redirect("timer:sessions")


class PomodoroPreferenceUpdateView(LoginRequiredMixin, FeedbackMessageMixin, UpdateView):
    """Update the student's Pomodoro timer durations."""

    model = PomodoroPreference
    form_class = PomodoroPreferenceForm
    template_name = "timer/preferences_form.html"
    success_url = reverse_lazy("timer:workspace")
    success_message = "Pomodoro timer preferences saved."

    def get_object(self, queryset=None):
        prefs, _ = PomodoroPreference.objects.get_or_create(student=self.request.user)
        return prefs


class LogPomodoroSessionAPIView(LoginRequiredMixin, View):
    """POST JSON endpoint to persist a completed Pomodoro focus session directly."""

    def post(self, request):
        payload = _parse_json_body(request)
        if payload is None:
            return JsonResponse({"error": "Invalid JSON payload."}, status=400)

        subject_id = payload.get("subject_id")
        task_id = payload.get("task_id")
        duration_minutes = payload.get("duration_minutes")
        cycles = payload.get("pomodoro_cycles", 1)
        notes = (payload.get("notes") or "").strip()

        try:
            duration_minutes = int(duration_minutes)
            cycles = max(1, int(cycles))
        except (TypeError, ValueError):
            return JsonResponse({"error": "Duration and cycles must be valid integers."}, status=400)

        if duration_minutes < 1 or duration_minutes > 720:
            return JsonResponse({"error": "Duration must be between 1 and 720 minutes."}, status=400)

        subject = Subject.objects.filter(pk=subject_id, student=request.user).first()
        if not subject:
            return JsonResponse({"error": "Valid subject selection is required."}, status=400)

        task = None
        if task_id:
            task = Task.objects.filter(pk=task_id, student=request.user).first()
            if not task:
                return JsonResponse({"error": "Selected task was not found."}, status=404)

        ended_at = timezone.now()
        started_at = ended_at - timedelta(minutes=duration_minutes)

        session = StudySession.objects.create(
            student=request.user,
            subject=subject,
            task=task,
            mode="pomodoro",
            started_at=started_at,
            ended_at=ended_at,
            duration_minutes=duration_minutes,
            pomodoro_cycles=cycles,
            notes=notes,
        )
        streak, newly_awarded = record_study_activity(
            request.user,
            timezone.localtime(started_at).date(),
        )

        return JsonResponse(
            {
                "status": "ok",
                "session_id": session.id,
                "duration_minutes": session.duration_minutes,
                "current_streak": streak.current_streak,
                "new_badges": [b.name for b in newly_awarded],
                "totals": get_timer_study_totals(request.user),
            },
            status=201,
        )
