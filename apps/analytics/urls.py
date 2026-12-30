"""URL routes for Performance Analytics and Chart.js JSON feeds."""
from django.urls import path

from apps.analytics.views import (
    AnalyticsDashboardView,
    ExamTrendsAPIView,
    MonthlyStudyHoursAPIView,
    StudyHoursChartAPIView,
    StudyVsMarksAPIView,
    SubjectDistributionAPIView,
    TaskCompletionAPIView,
    WeeklyStudyHoursAPIView,
)

app_name = "analytics"

urlpatterns = [
    path("", AnalyticsDashboardView.as_view(), name="dashboard"),
    path("api/study-hours/", StudyHoursChartAPIView.as_view(), name="api_study_hours"),
    path("api/weekly-hours/", WeeklyStudyHoursAPIView.as_view(), name="api_weekly_hours"),
    path("api/monthly-hours/", MonthlyStudyHoursAPIView.as_view(), name="api_monthly_hours"),
    path("api/subject-distribution/", SubjectDistributionAPIView.as_view(), name="api_subject_distribution"),
    path("api/task-completion/", TaskCompletionAPIView.as_view(), name="api_task_completion"),
    path("api/exam-trends/", ExamTrendsAPIView.as_view(), name="api_exam_trends"),
    path("api/study-vs-marks/", StudyVsMarksAPIView.as_view(), name="api_study_vs_marks"),
]
