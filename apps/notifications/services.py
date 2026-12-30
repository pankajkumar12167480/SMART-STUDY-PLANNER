"""Automated reminder generation service from tasks and upcoming exams."""
from datetime import timedelta
from django.apps import apps
from django.urls import reverse
from django.utils import timezone

from apps.notifications.models import Notification


def sync_student_reminders(student):
    """Idempotently generate deadline and exam reminders for a student."""
    if not student or not student.is_authenticated:
        return []

    now = timezone.now()
    today_iso = timezone.localdate().isoformat()
    created_items = []

    Task = apps.get_model("tasks", "Task")
    due_soon_tasks = Task.objects.filter(
        student=student,
        due_date__lte=now + timedelta(hours=48),
    ).exclude(status="completed")

    for task in due_soon_tasks:
        is_overdue = task.due_date < now
        source_key = f"task-{'overdue' if is_overdue else 'due'}-{task.pk}-{today_iso}"
        title = f"Overdue: {task.title}" if is_overdue else f"Due Soon: {task.title}"
        subject_label = task.subject.name if task.subject else "General"
        msg = (
            f"{subject_label} task is past its deadline."
            if is_overdue
            else f"{subject_label} task is due by {timezone.localtime(task.due_date).strftime('%b %d, %I:%M %p')}."
        )
        obj, created = Notification.objects.get_or_create(
            student=student,
            source_key=source_key,
            defaults={
                "category": "task_due",
                "title": title,
                "message": msg,
                "target_url": reverse("tasks:list"),
            },
        )
        if created:
            created_items.append(obj)

    Exam = apps.get_model("exams", "Exam")
    upcoming_exams = Exam.objects.filter(
        student=student,
        is_completed=False,
        exam_date__gte=now,
        exam_date__lte=now + timedelta(days=7),
    ).select_related("subject")

    for exam in upcoming_exams:
        source_key = f"exam-soon-{exam.pk}-{today_iso}"
        days_left = max(0, (timezone.localtime(exam.exam_date).date() - timezone.localdate()).days)
        countdown = "today" if days_left == 0 else f"in {days_left} day(s)"
        obj, created = Notification.objects.get_or_create(
            student=student,
            source_key=source_key,
            defaults={
                "category": "exam_upcoming",
                "title": f"Upcoming Exam: {exam.title}",
                "message": f"{exam.subject.name} assessment is scheduled {countdown}.",
                "target_url": reverse("exams:list"),
            },
        )
        if created:
            created_items.append(obj)

    return created_items
