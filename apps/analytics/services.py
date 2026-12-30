"""ORM aggregation services powering all 9 Performance Analytics metrics & Chart.js feeds."""
from datetime import datetime, time, timedelta
from django.apps import apps
from django.db.models import Avg, Sum
from django.utils import timezone

from apps.planner.services import compute_goal_progress


def _local_day_bounds(start_date, end_date):
    """Return timezone-aware (start_dt, end_dt) covering local dates inclusively."""
    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(start_date, time.min), tz)
    end_dt = timezone.make_aware(datetime.combine(end_date, time.max), tz)
    return start_dt, end_dt


def _shift_month(year, month, offset):
    """Shift (year, month) by offset months cleanly."""
    total_months = (year * 12 + (month - 1)) + offset
    new_year, zero_month = divmod(total_months, 12)
    return new_year, zero_month + 1


def get_analytics_summary(student):
    """Calculate all 9 core performance analytics metrics from real database records."""
    StudySession = apps.get_model("timer", "StudySession")
    Task = apps.get_model("tasks", "Task")
    ExamResult = apps.get_model("exams", "ExamResult")
    StudyGoal = apps.get_model("planner", "StudyGoal")
    StudyBlock = apps.get_model("planner", "StudyBlock")
    StudyStreak = apps.get_model("achievements", "StudyStreak")

    now_local = timezone.localtime(timezone.now())
    today = now_local.date()
    week_start = today - timedelta(days=today.weekday())
    prev_week_start = week_start - timedelta(days=7)
    prev_week_end = week_start - timedelta(days=1)
    month_start = today.replace(day=1)
    thirty_days_ago = today - timedelta(days=29)

    # 1, 2, 3: Daily, Weekly, Monthly & All-Time Study Hours
    all_sessions = StudySession.objects.filter(student=student)
    total_agg = all_sessions.aggregate(
        total_minutes=Sum("duration_minutes"),
        avg_minutes=Avg("duration_minutes"),
    )
    total_minutes = total_agg["total_minutes"] or 0
    avg_session_minutes = round(total_agg["avg_minutes"] or 0)

    today_minutes = (
        all_sessions.filter(started_at__range=_local_day_bounds(today, today)).aggregate(
            total=Sum("duration_minutes")
        )["total"]
        or 0
    )
    week_minutes = (
        all_sessions.filter(started_at__range=_local_day_bounds(week_start, today)).aggregate(
            total=Sum("duration_minutes")
        )["total"]
        or 0
    )
    prev_week_minutes = (
        all_sessions.filter(
            started_at__range=_local_day_bounds(prev_week_start, prev_week_end)
        ).aggregate(total=Sum("duration_minutes"))["total"]
        or 0
    )
    month_minutes = (
        all_sessions.filter(started_at__range=_local_day_bounds(month_start, today)).aggregate(
            total=Sum("duration_minutes")
        )["total"]
        or 0
    )

    # 5: Task Completion Percentage
    all_tasks = Task.objects.filter(student=student)
    total_tasks = all_tasks.count()
    completed_tasks = all_tasks.filter(status="completed").count()
    in_progress_tasks = all_tasks.filter(status="in_progress").count()
    todo_tasks = all_tasks.filter(status="todo").count()
    overdue_tasks = all_tasks.exclude(status="completed").filter(due_date__lt=now_local).count()
    task_completion_rate = round((completed_tasks / total_tasks) * 100) if total_tasks else 0

    # 6: Examination Performance
    results = list(ExamResult.objects.filter(exam__student=student).select_related("exam", "exam__subject"))
    percentages = [r.percentage for r in results]
    avg_exam_score = round(sum(percentages) / len(percentages), 1) if percentages else 0.0
    passed_exams = sum(1 for r in results if r.passed)
    exam_pass_rate = round((passed_exams / len(results)) * 100) if results else 0

    # 7: Study Goal Completion Rate
    goals = list(StudyGoal.objects.filter(student=student))
    goal_progress_list = [compute_goal_progress(g) for g in goals]
    goals_total = len(goal_progress_list)
    goals_achieved = sum(1 for item in goal_progress_list if item["is_achieved"])
    goal_completion_rate = round((goals_achieved / goals_total) * 100) if goals_total else 0
    avg_goal_progress = (
        round(sum(item["percent"] for item in goal_progress_list) / goals_total)
        if goals_total
        else 0
    )

    # 8: Study Consistency (distinct local study days in last 30 days + streak)
    recent_sessions = all_sessions.filter(started_at__range=_local_day_bounds(thirty_days_ago, today))
    active_days_set = {timezone.localtime(s.started_at).date() for s in recent_sessions}
    active_study_days_30d = len(active_days_set)
    consistency_rate = round((active_study_days_30d / 30) * 100)
    streak = StudyStreak.objects.filter(student=student).first()

    # 9: Productivity Trends (week-over-week change & planner adherence)
    if prev_week_minutes > 0:
        wow_delta_percent = round(((week_minutes - prev_week_minutes) / prev_week_minutes) * 100, 1)
    elif week_minutes > 0:
        wow_delta_percent = 100.0
    else:
        wow_delta_percent = 0.0

    scheduled_blocks = StudyBlock.objects.filter(student=student, scheduled_date__lte=today)
    total_blocks = scheduled_blocks.count()
    completed_blocks = scheduled_blocks.filter(status="completed").count()
    schedule_adherence_rate = round((completed_blocks / total_blocks) * 100) if total_blocks else 0

    return {
        "daily_study_hours": round(today_minutes / 60, 2),
        "daily_study_minutes": today_minutes,
        "weekly_study_hours": round(week_minutes / 60, 2),
        "weekly_study_minutes": week_minutes,
        "monthly_study_hours": round(month_minutes / 60, 2),
        "monthly_study_minutes": month_minutes,
        "total_study_hours": round(total_minutes / 60, 1),
        "total_minutes": total_minutes,
        "avg_session_minutes": avg_session_minutes,
        "completed_tasks": completed_tasks,
        "in_progress_tasks": in_progress_tasks,
        "todo_tasks": todo_tasks,
        "overdue_tasks": overdue_tasks,
        "total_tasks": total_tasks,
        "task_completion_rate": task_completion_rate,
        "avg_exam_score": avg_exam_score,
        "exam_pass_rate": exam_pass_rate,
        "exams_graded": len(results),
        "goals_total": goals_total,
        "goals_achieved": goals_achieved,
        "goal_completion_rate": goal_completion_rate,
        "avg_goal_progress": avg_goal_progress,
        "goal_progress_list": goal_progress_list[:5],
        "active_study_days_30d": active_study_days_30d,
        "consistency_rate": consistency_rate,
        "current_streak": streak.current_streak if streak else 0,
        "longest_streak": streak.longest_streak if streak else 0,
        "wow_delta_percent": wow_delta_percent,
        "schedule_adherence_rate": schedule_adherence_rate,
    }


def get_daily_study_hours_series(student, days=7):
    """Return daily completed vs planned study hours over the last N local days."""
    StudySession = apps.get_model("timer", "StudySession")
    StudyBlock = apps.get_model("planner", "StudyBlock")

    today = timezone.localdate()
    start_date = today - timedelta(days=days - 1)
    start_dt, end_dt = _local_day_bounds(start_date, today)

    completed_map = {}
    for sess in StudySession.objects.filter(student=student, started_at__range=(start_dt, end_dt)):
        local_day = timezone.localtime(sess.started_at).date()
        completed_map[local_day] = completed_map.get(local_day, 0) + sess.duration_minutes

    planned_map = {}
    for block in StudyBlock.objects.filter(student=student, scheduled_date__range=(start_date, today)):
        planned_map[block.scheduled_date] = planned_map.get(block.scheduled_date, 0) + block.duration_minutes

    labels = []
    completed = []
    planned = []
    for offset in range(days):
        d = start_date + timedelta(days=offset)
        labels.append(d.strftime("%a" if days <= 7 else "%b %d"))
        completed.append(round(completed_map.get(d, 0) / 60, 2))
        planned.append(round(planned_map.get(d, 0) / 60, 2))

    return {"labels": labels, "completed": completed, "planned": planned}


def get_weekly_study_hours_series(student, weeks=8):
    """Return weekly study hours and completed tasks across the last N Monday-Sunday weeks."""
    StudySession = apps.get_model("timer", "StudySession")
    Task = apps.get_model("tasks", "Task")

    today = timezone.localdate()
    current_week_start = today - timedelta(days=today.weekday())
    first_week_start = current_week_start - timedelta(weeks=weeks - 1)
    start_dt, end_dt = _local_day_bounds(first_week_start, today)

    sessions = StudySession.objects.filter(student=student, started_at__range=(start_dt, end_dt))
    week_minutes_map = {}
    for sess in sessions:
        d = timezone.localtime(sess.started_at).date()
        w_start = d - timedelta(days=d.weekday())
        week_minutes_map[w_start] = week_minutes_map.get(w_start, 0) + sess.duration_minutes

    completed_tasks = Task.objects.filter(
        student=student,
        status="completed",
        completed_at__range=(start_dt, end_dt),
    )
    week_tasks_map = {}
    for task in completed_tasks:
        if task.completed_at:
            d = timezone.localtime(task.completed_at).date()
            w_start = d - timedelta(days=d.weekday())
            week_tasks_map[w_start] = week_tasks_map.get(w_start, 0) + 1

    labels = []
    hours = []
    tasks_done = []
    for offset in range(weeks):
        w_start = first_week_start + timedelta(weeks=offset)
        labels.append(f"Wk {w_start.strftime('%b %d')}")
        hours.append(round(week_minutes_map.get(w_start, 0) / 60, 2))
        tasks_done.append(week_tasks_map.get(w_start, 0))

    return {"labels": labels, "hours": hours, "tasks_completed": tasks_done}


def get_monthly_study_hours_series(student, months=6):
    """Return monthly study hours across the last N calendar months."""
    StudySession = apps.get_model("timer", "StudySession")

    today = timezone.localdate()
    start_year, start_month = _shift_month(today.year, today.month, -(months - 1))
    first_day = today.replace(year=start_year, month=start_month, day=1)
    start_dt, end_dt = _local_day_bounds(first_day, today)

    month_minutes_map = {}
    for sess in StudySession.objects.filter(student=student, started_at__range=(start_dt, end_dt)):
        d = timezone.localtime(sess.started_at).date()
        key = (d.year, d.month)
        month_minutes_map[key] = month_minutes_map.get(key, 0) + sess.duration_minutes

    labels = []
    hours = []
    for offset in range(months):
        yr, mo = _shift_month(start_year, start_month, offset)
        label_date = today.replace(year=yr, month=mo, day=1)
        labels.append(label_date.strftime("%b %Y"))
        hours.append(round(month_minutes_map.get((yr, mo), 0) / 60, 2))

    return {"labels": labels, "hours": hours}


def get_subject_distribution_series(student):
    """Return hours studied, color tags, and percentage shares per subject."""
    Subject = apps.get_model("academics", "Subject")
    subjects = Subject.objects.filter(student=student).annotate(
        total_minutes=Sum("study_sessions__duration_minutes")
    )
    items = []
    grand_minutes = 0
    for subj in subjects:
        mins = subj.total_minutes or 0
        if mins > 0:
            grand_minutes += mins
            items.append({"subject": subj, "minutes": mins})

    labels = []
    hours = []
    colors = []
    percentages = []
    for item in items:
        subj = item["subject"]
        mins = item["minutes"]
        labels.append(subj.name)
        hours.append(round(mins / 60, 2))
        colors.append(subj.color_hex)
        percentages.append(round((mins / grand_minutes) * 100, 1) if grand_minutes else 0.0)

    return {
        "labels": labels,
        "hours": hours,
        "colors": colors,
        "percentages": percentages,
    }


def get_task_completion_series(student):
    """Return task counts grouped by status for Task Completion visualization."""
    Task = apps.get_model("tasks", "Task")
    qs = Task.objects.filter(student=student)
    completed = qs.filter(status="completed").count()
    in_progress = qs.filter(status="in_progress").count()
    todo = qs.filter(status="todo").count()
    total = completed + in_progress + todo
    completion_pct = round((completed / total) * 100) if total else 0
    return {
        "labels": ["Completed", "In Progress", "To Do"],
        "counts": [completed, in_progress, todo],
        "colors": ["#10b981", "#4f46e5", "#cbd5e1"],
        "completion_percentage": completion_pct,
        "total": total,
    }


def get_exam_trends_series(student):
    """Return chronological exam score percentages."""
    ExamResult = apps.get_model("exams", "ExamResult")
    results = (
        ExamResult.objects.filter(exam__student=student)
        .select_related("exam", "exam__subject")
        .order_by("exam__exam_date")
    )
    labels = [f"{r.exam.subject.code or r.exam.subject.name}: {r.exam.title}" for r in results]
    scores = [r.percentage for r in results]
    return {"labels": labels, "scores": scores}


def get_study_vs_marks_series(student):
    """Compare total hours studied vs average exam percentage per subject."""
    Subject = apps.get_model("academics", "Subject")
    ExamResult = apps.get_model("exams", "ExamResult")

    results_by_subject = {}
    for res in ExamResult.objects.filter(exam__student=student).select_related("exam"):
        results_by_subject.setdefault(res.exam.subject_id, []).append(res.percentage)

    subjects = Subject.objects.filter(student=student).annotate(
        total_minutes=Sum("study_sessions__duration_minutes")
    )
    labels = []
    study_hours = []
    avg_marks = []

    for subj in subjects:
        pcts = results_by_subject.get(subj.pk, [])
        if pcts or (subj.total_minutes or 0) > 0:
            labels.append(subj.code or subj.name)
            study_hours.append(round((subj.total_minutes or 0) / 60, 2))
            avg_marks.append(round(sum(pcts) / len(pcts), 1) if pcts else 0.0)

    return {"labels": labels, "study_hours": study_hours, "avg_marks": avg_marks}
