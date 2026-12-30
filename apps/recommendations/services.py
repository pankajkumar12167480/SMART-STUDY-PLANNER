"""Modular Python rule-driven Smart Study Recommendation Engine.

Evaluates 6 educational productivity rules strictly against user-owned DB records:
1. Exam percentage < 40% -> Critical revision recommendation.
2. Subject unstudied for several days -> Schedule study session recommendation.
3. Overdue assignments -> Prioritize pending assignments.
4. Repeatedly incomplete daily study goals -> Adjust schedule/target recommendation.
5. Approaching exam dates -> Targeted revision session recommendation.
6. Consistent goal completion -> Positive feedback reinforcement.
"""
from datetime import datetime, time, timedelta
from django.apps import apps
from django.db import transaction
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from apps.recommendations.models import StudyRecommendation


def _local_day_bounds(start_date, end_date):
    tz = timezone.get_current_timezone()
    return (
        timezone.make_aware(datetime.combine(start_date, time.min), tz),
        timezone.make_aware(datetime.combine(end_date, time.max), tz),
    )


def _rule_low_exam_scores(student, today):
    """Rule 1: Exam percentage < 40% triggers critical additional revision."""
    ExamResult = apps.get_model("exams", "ExamResult")
    results = (
        ExamResult.objects.filter(exam__student=student)
        .select_related("exam", "exam__subject")
        .order_by("-exam__exam_date")
    )

    candidates = []
    seen_subjects = set()
    for res in results:
        pct = res.percentage
        subj = res.exam.subject
        if pct < 40.0 and subj.pk not in seen_subjects:
            seen_subjects.add(subj.pk)
            candidates.append(
                {
                    "rule_key": f"low-exam-40-subj-{subj.pk}",
                    "subject": subj,
                    "priority_level": "critical",
                    "priority_score": 98.0,
                    "reason_code": "low_exam_score",
                    "title": f"Urgent Revision Needed in {subj.name}",
                    "explanation": (
                        f"Your score on '{res.exam.title}' was {pct}% ({res.obtained_marks}/{res.max_marks}), "
                        f"which is below the 40% passing threshold."
                    ),
                    "action_summary": (
                        f"Review core fundamentals in {subj.name}, rework missed exam questions, "
                        "and schedule two 60-minute revision blocks this week."
                    ),
                    "action_url": reverse("academics:detail", kwargs={"pk": subj.pk}),
                    "recommended_minutes": 90,
                    "generated_for_date": today,
                }
            )
    return candidates


def _rule_neglected_subjects(student, today, inactivity_days=4):
    """Rule 2: Subjects not studied for several days trigger scheduling advice."""
    Subject = apps.get_model("academics", "Subject")
    StudySession = apps.get_model("timer", "StudySession")

    candidates = []
    subjects = Subject.objects.filter(student=student, is_archived=False)
    for subj in subjects:
        last_session = (
            StudySession.objects.filter(student=student, subject=subj)
            .order_by("-started_at")
            .first()
        )
        if last_session is None:
            days_since_created = (today - timezone.localtime(subj.created_at).date()).days
            if days_since_created >= inactivity_days or Subject.objects.filter(student=student).count() <= 6:
                candidates.append(
                    {
                        "rule_key": f"neglected-subj-{subj.pk}",
                        "subject": subj,
                        "priority_level": "medium",
                        "priority_score": 68.0,
                        "reason_code": "neglected_subject",
                        "title": f"Schedule First Study Session for {subj.name}",
                        "explanation": f"No study sessions have been logged for {subj.name} yet.",
                        "action_summary": (
                            f"Add a 45-minute study block for {subj.name} in your planner or start a focus timer."
                        ),
                        "action_url": reverse("planner:block_create"),
                        "recommended_minutes": 45,
                        "generated_for_date": today,
                    }
                )
        else:
            last_date = timezone.localtime(last_session.started_at).date()
            days_gap = (today - last_date).days
            if days_gap >= inactivity_days:
                candidates.append(
                    {
                        "rule_key": f"neglected-subj-{subj.pk}",
                        "subject": subj,
                        "priority_level": "medium",
                        "priority_score": min(82.0, 62.0 + days_gap * 2),
                        "reason_code": "neglected_subject",
                        "title": f"Reconnect with {subj.name} ({days_gap} days idle)",
                        "explanation": (
                            f"You have not studied {subj.name} for {days_gap} days "
                            f"(last session on {last_date.strftime('%b %d')})."
                        ),
                        "action_summary": (
                            f"Schedule a 50-minute review block for {subj.name} today to keep retention strong."
                        ),
                        "action_url": reverse("planner:block_create"),
                        "recommended_minutes": 50,
                        "generated_for_date": today,
                    }
                )
    return candidates


def _rule_overdue_assignments(student, today, now):
    """Rule 3: Overdue assignments trigger high-priority task triage."""
    Task = apps.get_model("tasks", "Task")
    overdue_qs = (
        Task.objects.filter(student=student, due_date__lt=now)
        .exclude(status="completed")
        .select_related("subject")
        .order_by("due_date")
    )
    count = overdue_qs.count()
    if count == 0:
        return []

    oldest = overdue_qs.first()
    subject_name = oldest.subject.name if oldest.subject else "General"
    return [
        {
            "rule_key": "overdue-assignments",
            "subject": oldest.subject,
            "priority_level": "high",
            "priority_score": min(96.0, 86.0 + count * 2),
            "reason_code": "overdue_tasks",
            "title": f"Prioritize {count} Overdue Assignment(s)",
            "explanation": (
                f"You currently have {count} overdue task(s), starting with '{oldest.title}' "
                f"({subject_name}, due {timezone.localtime(oldest.due_date).strftime('%b %d')})."
            ),
            "action_summary": (
                f"Complete '{oldest.title}' before starting lower-priority reading so backlog does not grow."
            ),
            "action_url": reverse("tasks:list"),
            "recommended_minutes": oldest.estimated_minutes or 60,
            "generated_for_date": today,
        }
    ]


def _rule_daily_goal_patterns(student, today):
    """Rules 4 & 6: Detect repeated incomplete daily goals OR consistent goal completion."""
    StudySession = apps.get_model("timer", "StudySession")
    StudyStreak = apps.get_model("achievements", "StudyStreak")
    StudyGoal = apps.get_model("planner", "StudyGoal")
    from apps.planner.services import compute_goal_progress

    profile = getattr(student, "profile", None)
    daily_target = profile.daily_study_target_minutes if profile else 180

    # Look at the past 5 completed days (today-5 through today-1)
    window_start = today - timedelta(days=5)
    window_end = today - timedelta(days=1)
    start_dt, end_dt = _local_day_bounds(window_start, window_end)

    sessions = StudySession.objects.filter(student=student, started_at__range=(start_dt, end_dt))
    day_minutes = {}
    for sess in sessions:
        d = timezone.localtime(sess.started_at).date()
        day_minutes[d] = day_minutes.get(d, 0) + sess.duration_minutes

    account_age_days = (today - timezone.localtime(student.date_joined).date()).days
    evaluated_days = min(5, max(0, account_age_days))

    candidates = []

    if evaluated_days >= 3:
        met_days = 0
        missed_days = 0
        for offset in range(1, evaluated_days + 1):
            d = today - timedelta(days=offset)
            if day_minutes.get(d, 0) >= daily_target:
                met_days += 1
            else:
                missed_days += 1

        # Rule 4: Repeatedly incomplete daily study goals
        if missed_days >= 3:
            candidates.append(
                {
                    "rule_key": "incomplete-daily-goals",
                    "subject": None,
                    "priority_level": "high",
                    "priority_score": 84.0,
                    "reason_code": "incomplete_daily_goals",
                    "title": "Adjust Your Daily Study Schedule",
                    "explanation": (
                        f"Your daily target of {daily_target} minutes was missed on {missed_days} "
                        f"of the last {evaluated_days} days."
                    ),
                    "action_summary": (
                        "Break study time into shorter 25-minute Pomodoro blocks earlier in the day, "
                        "or adjust your daily target in Settings to a sustainable pace."
                    ),
                    "action_url": reverse("accounts:profile_edit"),
                    "recommended_minutes": 30,
                    "generated_for_date": today,
                }
            )

        # Rule 6: Consistent goal completion positive feedback
        elif met_days >= 3:
            candidates.append(
                {
                    "rule_key": "positive-goal-consistency",
                    "subject": None,
                    "priority_level": "positive",
                    "priority_score": 45.0,
                    "reason_code": "positive_feedback",
                    "title": "Great Consistency! Keep Your Momentum Going",
                    "explanation": (
                        f"You met your daily study target on {met_days} of the last {evaluated_days} days."
                    ),
                    "action_summary": (
                        "Your routine is working well—maintain your current study blocks and reward yourself with scheduled breaks."
                    ),
                    "action_url": reverse("achievements:list"),
                    "recommended_minutes": 25,
                    "generated_for_date": today,
                }
            )
            return candidates

    # Additional Rule 6 check: streak >= 3 or achieved StudyGoal even for newer accounts
    streak = StudyStreak.objects.filter(student=student).first()
    achieved_goals = sum(
        1 for g in StudyGoal.objects.filter(student=student) if compute_goal_progress(g)["is_achieved"]
    )
    if (streak and streak.current_streak >= 3) or achieved_goals >= 1:
        streak_days = streak.current_streak if streak else 0
        reason_detail = (
            f"a {streak_days}-day active study streak"
            if streak_days >= 3
            else f"{achieved_goals} achieved study goal(s)"
        )
        candidates.append(
            {
                "rule_key": "positive-goal-consistency",
                "subject": None,
                "priority_level": "positive",
                "priority_score": 45.0,
                "reason_code": "positive_feedback",
                "title": "Consistent Progress Recognized!",
                "explanation": f"You have built {reason_detail} through steady study habits.",
                "action_summary": "Keep logging daily focus sessions to unlock your next achievement milestone.",
                "action_url": reverse("achievements:list"),
                "recommended_minutes": 25,
                "generated_for_date": today,
            }
        )

    return candidates


def _rule_approaching_exams(student, today, now):
    """Rule 5: Approaching exams within 10 days trigger revision recommendations."""
    Exam = apps.get_model("exams", "Exam")
    soon_exams = (
        Exam.objects.filter(
            student=student,
            is_completed=False,
            exam_date__gte=now,
            exam_date__lte=now + timedelta(days=10),
        )
        .select_related("subject")
        .order_by("exam_date")
    )

    candidates = []
    for exam in soon_exams[:4]:
        days_left = max(0, (timezone.localtime(exam.exam_date).date() - today).days)
        if days_left <= 3:
            level = "critical"
            score = 95.0 - days_left
        elif days_left <= 7:
            level = "high"
            score = 88.0 - days_left
        else:
            level = "medium"
            score = 76.0 - days_left

        countdown = "today" if days_left == 0 else f"in {days_left} day(s)"
        candidates.append(
            {
                "rule_key": f"exam-soon-{exam.pk}",
                "subject": exam.subject,
                "priority_level": level,
                "priority_score": score,
                "reason_code": "exam_soon",
                "title": f"Revision Session for '{exam.title}' ({exam.subject.name})",
                "explanation": (
                    f"Your {exam.get_exam_type_display().lower()} is scheduled {countdown} "
                    f"on {timezone.localtime(exam.exam_date).strftime('%b %d, %I:%M %p')}."
                ),
                "action_summary": (
                    f"Schedule a focused revision session covering: "
                    f"{exam.syllabus_scope or 'all assigned syllabus topics'}."
                ),
                "action_url": reverse("timer:workspace"),
                "recommended_minutes": 90 if days_left <= 3 else 60,
                "generated_for_date": today,
            }
        )
    return candidates


def generate_recommendations_for_student(student, force_refresh=False):
    """Run all 6 rule evaluators, deduplicate via rule_key, and return active items."""
    now = timezone.now()
    today = timezone.localdate()

    candidates = []
    candidates.extend(_rule_low_exam_scores(student, today))
    candidates.extend(_rule_approaching_exams(student, today, now))
    candidates.extend(_rule_overdue_assignments(student, today, now))
    candidates.extend(_rule_daily_goal_patterns(student, today))
    candidates.extend(_rule_neglected_subjects(student, today))

    candidate_map = {}
    for item in candidates:
        key = item["rule_key"]
        if key not in candidate_map:
            candidate_map[key] = item

    with transaction.atomic():
        existing_today = {
            rec.rule_key: rec
            for rec in StudyRecommendation.objects.select_for_update().filter(
                student=student,
                generated_for_date=today,
            )
        }

        if force_refresh:
            # Remove stale active rules that no longer trigger, while preserving completed/dismissed choices
            for key, existing_rec in existing_today.items():
                if existing_rec.status == "active" and key not in candidate_map:
                    existing_rec.delete()

        for key, item in candidate_map.items():
            existing_rec = existing_today.get(key)
            if existing_rec:
                # Never resurrect completed or dismissed recommendations on the same day
                if existing_rec.status in ("completed", "dismissed"):
                    continue
                if force_refresh:
                    for field in (
                        "subject",
                        "priority_level",
                        "priority_score",
                        "reason_code",
                        "title",
                        "explanation",
                        "action_summary",
                        "action_url",
                        "recommended_minutes",
                    ):
                        setattr(existing_rec, field, item[field])
                    existing_rec.save()
            else:
                StudyRecommendation.objects.create(student=student, **item)

    return StudyRecommendation.objects.filter(
        student=student,
        generated_for_date=today,
        status="active",
    ).select_related("subject")
