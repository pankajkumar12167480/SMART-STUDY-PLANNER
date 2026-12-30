"""Services for updating daily study streaks and awarding milestone badges."""
from datetime import timedelta
from django.apps import apps
from django.db.models import Sum
from django.utils import timezone

from apps.achievements.models import Badge, StudentBadge, StudyStreak

DEFAULT_BADGES = [
    {
        "code": "first-spark",
        "name": "First Focus",
        "description": "Log at least 1 hour of focused study.",
        "icon_class": "bi-lightning-charge-fill",
        "rule_type": "total_hours",
        "threshold": 1,
    },
    {
        "code": "deep-learner-10h",
        "name": "Deep Learner",
        "description": "Reach 10 total hours of logged study time.",
        "icon_class": "bi-hourglass-split",
        "rule_type": "total_hours",
        "threshold": 10,
    },
    {
        "code": "scholar-50h",
        "name": "Dedicated Scholar",
        "description": "Accumulate 50 hours of focused study.",
        "icon_class": "bi-mortarboard-fill",
        "rule_type": "total_hours",
        "threshold": 50,
    },
    {
        "code": "streak-3",
        "name": "3-Day Momentum",
        "description": "Study consistently for 3 consecutive days.",
        "icon_class": "bi-fire",
        "rule_type": "streak_days",
        "threshold": 3,
    },
    {
        "code": "streak-7",
        "name": "Weekly Warrior",
        "description": "Maintain a 7-day study streak.",
        "icon_class": "bi-trophy-fill",
        "rule_type": "streak_days",
        "threshold": 7,
    },
    {
        "code": "pomodoro-10",
        "name": "Pomodoro Pro",
        "description": "Complete 10 Pomodoro focus cycles.",
        "icon_class": "bi-stopwatch-fill",
        "rule_type": "pomodoro_count",
        "threshold": 10,
    },
    {
        "code": "task-finisher-5",
        "name": "Task Finisher",
        "description": "Complete 5 academic tasks or assignments.",
        "icon_class": "bi-check2-all",
        "rule_type": "tasks_completed",
        "threshold": 5,
    },
]


def ensure_default_badges():
    """Ensure the standard achievement badges exist in the database."""
    for spec in DEFAULT_BADGES:
        Badge.objects.get_or_create(code=spec["code"], defaults=spec)


def get_student_achievement_metrics(student):
    """Aggregate live study metrics from ORM for badge and streak display."""
    StudySession = apps.get_model("timer", "StudySession")
    Task = apps.get_model("tasks", "Task")

    streak, _ = StudyStreak.objects.get_or_create(student=student)
    session_totals = StudySession.objects.filter(student=student).aggregate(
        total_minutes=Sum("duration_minutes"),
        total_cycles=Sum("pomodoro_cycles"),
    )
    total_minutes = session_totals["total_minutes"] or 0
    total_hours = total_minutes // 60
    total_cycles = session_totals["total_cycles"] or 0
    tasks_completed = Task.objects.filter(student=student, status="completed").count()

    return {
        "streak_days": streak.current_streak,
        "longest_streak": streak.longest_streak,
        "total_hours": total_hours,
        "total_minutes": total_minutes,
        "pomodoro_count": total_cycles,
        "tasks_completed": tasks_completed,
    }


def evaluate_badges_for_student(student):
    """Evaluate all badge thresholds and award any newly unlocked badges."""
    ensure_default_badges()
    metrics = get_student_achievement_metrics(student)
    earned_ids = set(
        StudentBadge.objects.filter(student=student).values_list("badge_id", flat=True)
    )
    newly_awarded = []

    for badge in Badge.objects.all():
        if badge.id in earned_ids:
            continue
        current_metric = metrics.get(badge.rule_type, 0)
        if current_metric >= badge.threshold:
            _, created = StudentBadge.objects.get_or_create(student=student, badge=badge)
            if created:
                newly_awarded.append(badge)
    return newly_awarded


def record_study_activity(student, activity_date=None):
    """Update a student's daily study streak and evaluate unlocked badges."""
    study_date = activity_date or timezone.localdate()
    streak, _ = StudyStreak.objects.get_or_create(student=student)

    if streak.last_study_date is None:
        streak.current_streak = 1
        streak.last_study_date = study_date
    elif study_date == streak.last_study_date:
        pass
    elif study_date == streak.last_study_date + timedelta(days=1):
        streak.current_streak += 1
        streak.last_study_date = study_date
    elif study_date > streak.last_study_date:
        streak.current_streak = 1
        streak.last_study_date = study_date

    if streak.current_streak > streak.longest_streak:
        streak.longest_streak = streak.current_streak
    streak.save()

    newly_awarded = evaluate_badges_for_student(student)
    return streak, newly_awarded
