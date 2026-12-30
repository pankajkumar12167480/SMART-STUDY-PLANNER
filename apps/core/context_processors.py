"""Global template context processors for navigation and live header metadata."""
from apps.achievements.models import StudyStreak
from apps.notifications.models import Notification
from apps.tasks.models import Task
from apps.timer.models import ActiveStudyTimer


def global_ui_context(request):
    """Expose navigation state, profile, unread notifications, active timer, and live counts."""
    resolver_match = getattr(request, "resolver_match", None)
    namespace = resolver_match.namespace if resolver_match else ""

    context = {
        "active_namespace": namespace,
        "student_profile": None,
        "unread_notifications_count": 0,
        "recent_notifications": [],
        "pending_tasks_count": 0,
        "current_streak_days": 0,
        "active_study_timer": None,
    }

    if not request.user.is_authenticated:
        return context

    unread_qs = Notification.objects.filter(student=request.user, is_read=False)
    streak = StudyStreak.objects.filter(student=request.user).first()
    active_timer = (
        ActiveStudyTimer.objects.filter(student=request.user)
        .select_related("subject")
        .first()
    )

    context.update(
        {
            "student_profile": getattr(request.user, "profile", None),
            "unread_notifications_count": unread_qs.count(),
            "recent_notifications": list(unread_qs[:4]),
            "pending_tasks_count": Task.objects.filter(student=request.user)
            .exclude(status="completed")
            .count(),
            "current_streak_days": streak.current_streak if streak else 0,
            "active_study_timer": active_timer,
        }
    )
    return context
