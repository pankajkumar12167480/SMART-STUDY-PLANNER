"""Service functions computing live StudyGoal progress from DB records."""
from datetime import datetime, time
from django.apps import apps
from django.db.models import Sum
from django.utils import timezone


def compute_goal_progress(goal):
    """Calculate current achieved value and percentage for a StudyGoal."""
    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(goal.start_date, time.min), tz)
    end_dt = timezone.make_aware(datetime.combine(goal.end_date, time.max), tz)

    current_value = 0.0
    unit_label = "hrs"

    if goal.goal_type == "task_count":
        unit_label = "tasks"
        Task = apps.get_model("tasks", "Task")
        qs = Task.objects.filter(
            student_id=goal.student_id,
            status="completed",
            completed_at__range=(start_dt, end_dt),
        )
        if goal.subject_id:
            qs = qs.filter(subject_id=goal.subject_id)
        current_value = float(qs.count())
    else:
        StudySession = apps.get_model("timer", "StudySession")
        qs = StudySession.objects.filter(
            student_id=goal.student_id,
            started_at__range=(start_dt, end_dt),
        )
        if goal.subject_id:
            qs = qs.filter(subject_id=goal.subject_id)
        total_minutes = qs.aggregate(total=Sum("duration_minutes"))["total"] or 0
        current_value = round(total_minutes / 60.0, 2)

    target = float(goal.target_value or 1)
    percent = min(100, round((current_value / target) * 100)) if target > 0 else 0
    return {
        "goal": goal,
        "current_value": current_value,
        "target_value": target,
        "percent": percent,
        "unit_label": unit_label,
        "is_achieved": current_value >= target,
    }
