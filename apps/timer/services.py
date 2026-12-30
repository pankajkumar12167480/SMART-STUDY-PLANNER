"""Services for calculating daily/weekly study hours and managing active timer state."""
from datetime import datetime, time, timedelta
from django.db.models import Sum
from django.utils import timezone

from apps.timer.models import PomodoroPreference, StudySession


def get_timer_study_totals(student):
    """Calculate exact daily and weekly study hours/minutes from StudySession records."""
    now_local = timezone.localtime(timezone.now())
    today = now_local.date()
    week_start = today - timedelta(days=today.weekday())
    tz = timezone.get_current_timezone()

    day_start = timezone.make_aware(datetime.combine(today, time.min), tz)
    day_end = timezone.make_aware(datetime.combine(today, time.max), tz)
    week_start_dt = timezone.make_aware(datetime.combine(week_start, time.min), tz)

    daily_minutes = (
        StudySession.objects.filter(
            student=student,
            started_at__range=(day_start, day_end),
        ).aggregate(total=Sum("duration_minutes"))["total"]
        or 0
    )
    weekly_minutes = (
        StudySession.objects.filter(
            student=student,
            started_at__range=(week_start_dt, day_end),
        ).aggregate(total=Sum("duration_minutes"))["total"]
        or 0
    )

    return {
        "daily_minutes": daily_minutes,
        "daily_hours": round(daily_minutes / 60, 2),
        "weekly_minutes": weekly_minutes,
        "weekly_hours": round(weekly_minutes / 60, 2),
        "today_sessions_count": StudySession.objects.filter(
            student=student,
            started_at__range=(day_start, day_end),
        ).count(),
    }


def get_target_seconds_for_mode(student, timer_mode):
    """Return configured target seconds for focus, short_break, or long_break."""
    prefs, _ = PomodoroPreference.objects.get_or_create(student=student)
    mapping = {
        "focus": prefs.focus_minutes * 60,
        "short_break": prefs.short_break_minutes * 60,
        "long_break": prefs.long_break_minutes * 60,
    }
    return mapping.get(timer_mode, prefs.focus_minutes * 60)
