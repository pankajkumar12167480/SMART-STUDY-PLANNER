"""URL routes for Pomodoro Timer, Active Timer State API, and Session History."""
from django.urls import path

from apps.timer.views import (
    LogPomodoroSessionAPIView,
    ManualStudySessionCreateView,
    PomodoroPreferenceUpdateView,
    StudySessionDeleteView,
    StudySessionListView,
    TimerDiscardAPIView,
    TimerPauseAPIView,
    TimerResumeAPIView,
    TimerStartAPIView,
    TimerStatusAPIView,
    TimerStopAPIView,
    TimerWorkspaceView,
)

app_name = "timer"

urlpatterns = [
    path("", TimerWorkspaceView.as_view(), name="workspace"),
    path("sessions/", StudySessionListView.as_view(), name="sessions"),
    path("sessions/manual/", ManualStudySessionCreateView.as_view(), name="manual_create"),
    path("sessions/<int:pk>/delete/", StudySessionDeleteView.as_view(), name="session_delete"),
    path("preferences/", PomodoroPreferenceUpdateView.as_view(), name="preferences"),
    path("api/status/", TimerStatusAPIView.as_view(), name="api_status"),
    path("api/start/", TimerStartAPIView.as_view(), name="api_start"),
    path("api/pause/", TimerPauseAPIView.as_view(), name="api_pause"),
    path("api/resume/", TimerResumeAPIView.as_view(), name="api_resume"),
    path("api/stop/", TimerStopAPIView.as_view(), name="api_stop"),
    path("api/discard/", TimerDiscardAPIView.as_view(), name="api_discard"),
    path("api/log-session/", LogPomodoroSessionAPIView.as_view(), name="api_log_session"),
]
