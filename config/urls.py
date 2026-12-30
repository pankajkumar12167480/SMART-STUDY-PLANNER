"""Root URL configuration for Student Study Planner & Performance Tracker."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import redirect, render
from django.urls import include, path

from apps.core.views import health_check_view


def home_redirect_view(request):
    """Route authenticated users to their dashboard and render the landing page for guests."""
    if request.user.is_authenticated:
        return redirect("dashboard:index")
    return render(request, "landing.html")


urlpatterns = [
    path("", home_redirect_view, name="home"),
    path("health/", health_check_view, name="health_check"),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("subjects/", include("apps.academics.urls")),
    path("planner/", include("apps.planner.urls")),
    path("tasks/", include("apps.tasks.urls")),
    path("timer/", include("apps.timer.urls")),
    path("exams/", include("apps.exams.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("resources/", include("apps.resources.urls")),
    path("achievements/", include("apps.achievements.urls")),
    path("recommendations/", include("apps.recommendations.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = "apps.core.views.error_403_view"
handler404 = "apps.core.views.error_404_view"
handler500 = "apps.core.views.error_500_view"
