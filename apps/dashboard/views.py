"""Views for the database-driven Student Dashboard."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.views.generic import TemplateView

from apps.academics.models import Subject
from apps.accounts.models import StudentProfile
from apps.achievements.models import StudyStreak
from apps.analytics.services import get_analytics_summary, get_daily_study_hours_series
from apps.core.templatetags.core_tags import format_minutes
from apps.exams.models import Exam, ExamResult
from apps.notifications.services import sync_student_reminders
from apps.planner.models import StudyBlock
from apps.recommendations.services import generate_recommendations_for_student
from apps.tasks.models import Task
from apps.timer.models import StudySession


class DashboardView(LoginRequiredMixin, TemplateView):
    """Main student dashboard displaying 100% live ORM-aggregated metrics."""

    template_name = "dashboard/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        profile, _ = StudentProfile.objects.get_or_create(user=user)
        now = timezone.localtime(timezone.now())
        today = now.date()
        sync_student_reminders(user)

        if now.hour < 12:
            greeting = "Good morning"
        elif now.hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        # 1. Daily study time & goal ring
        daily_target_minutes = profile.daily_study_target_minutes or 180
        completed_today_minutes = (
            StudySession.objects.filter(student=user, started_at__date=today).aggregate(
                total=Sum("duration_minutes")
            )["total"]
            or 0
        )
        daily_goal_percent = (
            min(100, round((completed_today_minutes / daily_target_minutes) * 100))
            if daily_target_minutes > 0
            else 0
        )
        remaining_minutes = max(0, daily_target_minutes - completed_today_minutes)
        daily_target_subtitle = f"Target: {format_minutes(daily_target_minutes)}"

        # 2. Task stats & upcoming assignments
        pending_tasks_qs = (
            Task.objects.filter(student=user)
            .exclude(status="completed")
            .select_related("subject")
            .order_by("due_date")
        )
        pending_tasks_count = pending_tasks_qs.count()
        overdue_tasks_count = pending_tasks_qs.filter(due_date__lt=now).count()
        upcoming_assignments = list(pending_tasks_qs[:5])

        # 3. Upcoming exams
        upcoming_exams_qs = (
            Exam.objects.filter(student=user, is_completed=False, exam_date__gte=now)
            .select_related("subject")
            .order_by("exam_date")
        )
        upcoming_exams_count = upcoming_exams_qs.count()
        upcoming_exams = []
        for exam in upcoming_exams_qs[:4]:
            days_left = max(0, (timezone.localtime(exam.exam_date).date() - today).days)
            tone = "danger" if days_left <= 3 else ("warning" if days_left <= 7 else "info")
            countdown = "Today" if days_left == 0 else f"{days_left} day{'s' if days_left != 1 else ''} left"
            upcoming_exams.append({"exam": exam, "countdown": countdown, "tone": tone})

        # 4. Streak stats
        streak, _ = StudyStreak.objects.get_or_create(student=user)

        # 5. Subject-wise progress cards
        subjects = (
            Subject.objects.filter(student=user, is_archived=False)
            .annotate(
                topic_count=Count("topics", distinct=True),
                completed_topic_count=Count(
                    "topics", filter=Q(topics__is_completed=True), distinct=True
                ),
                logged_minutes=Sum("study_sessions__duration_minutes"),
            )
            .order_by("name")[:6]
        )
        # Preload exam results in a single query to avoid N+1 per subject
        results_by_subject = {}
        for res in ExamResult.objects.filter(exam__student=user).select_related("exam"):
            results_by_subject.setdefault(res.exam.subject_id, []).append(res.percentage)

        subject_progress_cards = []
        for subj in subjects:
            topic_pct = (
                round((subj.completed_topic_count / subj.topic_count) * 100)
                if subj.topic_count
                else 0
            )
            subj_pcts = results_by_subject.get(subj.pk, [])
            avg_score = (
                f"{round(sum(subj_pcts) / len(subj_pcts), 1)}%"
                if subj_pcts
                else "No marks"
            )
            subject_progress_cards.append(
                {
                    "subject": subj,
                    "progress": topic_pct,
                    "hours_studied": format_minutes(subj.logged_minutes or 0),
                    "avg_score": avg_score,
                }
            )

        # 6. Today's Study Schedule
        todays_schedule = (
            StudyBlock.objects.filter(student=user, scheduled_date=today)
            .select_related("subject")
            .order_by("start_time")
        )

        # 7. Weekly Chart JSON data + Analytics Summary + Recent Activity + Smart Recommendations
        weekly_series = get_daily_study_hours_series(user, days=7)
        analytics_summary = get_analytics_summary(user)
        recent_sessions = (
            StudySession.objects.filter(student=user)
            .select_related("subject", "task")
            .order_by("-started_at")[:5]
        )
        recommendations = generate_recommendations_for_student(user)[:3]

        context.update(
            {
                "greeting": greeting,
                "today_date": today,
                "profile": profile,
                "daily_target_minutes": daily_target_minutes,
                "daily_target_subtitle": daily_target_subtitle,
                "completed_today_minutes": completed_today_minutes,
                "remaining_minutes": remaining_minutes,
                "daily_goal_percent": daily_goal_percent,
                "pending_tasks_count": pending_tasks_count,
                "overdue_tasks_count": overdue_tasks_count,
                "upcoming_exams_count": upcoming_exams_count,
                "nearest_exam_label": (
                    upcoming_exams[0]["countdown"] if upcoming_exams else "No upcoming exams"
                ),
                "streak": streak,
                "subject_progress_cards": subject_progress_cards,
                "todays_schedule": todays_schedule,
                "upcoming_assignments": upcoming_assignments,
                "upcoming_exams": upcoming_exams,
                "weekly_series": weekly_series,
                "analytics_summary": analytics_summary,
                "recent_sessions": recent_sessions,
                "recommendations": recommendations,
            }
        )
        return context
