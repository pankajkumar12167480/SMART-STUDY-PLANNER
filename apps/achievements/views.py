"""Views for Study Streak and Achievement Badges."""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from apps.achievements.models import Badge, StudentBadge, StudyStreak
from apps.achievements.services import evaluate_badges_for_student, get_student_achievement_metrics


class AchievementListView(LoginRequiredMixin, TemplateView):
    """Display the student's streak metrics, earned badges, and milestone progress."""

    template_name = "achievements/achievement_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        evaluate_badges_for_student(self.request.user)
        streak, _ = StudyStreak.objects.get_or_create(student=self.request.user)
        metrics = get_student_achievement_metrics(self.request.user)

        earned_map = {
            sb.badge_id: sb
            for sb in StudentBadge.objects.filter(student=self.request.user).select_related("badge")
        }

        badge_cards = []
        for badge in Badge.objects.all():
            current_val = metrics.get(badge.rule_type, 0)
            progress = min(100, round((current_val / badge.threshold) * 100)) if badge.threshold else 100
            award = earned_map.get(badge.id)
            badge_cards.append(
                {
                    "badge": badge,
                    "is_earned": award is not None,
                    "earned_at": award.earned_at if award else None,
                    "current_value": current_val,
                    "progress": progress,
                }
            )

        context.update(
            {
                "streak": streak,
                "metrics": metrics,
                "badge_cards": badge_cards,
                "earned_count": len(earned_map),
                "total_badges": len(badge_cards),
            }
        )
        return context
