# StudyFlow — Student Study Planner & Performance Tracker

A full-stack, modular Django web application built for engineering and university students to plan study schedules, manage subjects and assignments, track focus sessions with a server-persisted Pomodoro timer, record exam marks, and analyze academic performance.

## Core Modules

1. **Authentication & Student Profile (`apps/accounts`)**: Email-or-username sign-in, registration, password management, academic profile, avatar uploads, and daily study target settings.
2. **Database-Driven Dashboard (`apps/dashboard`)**: Real-time KPIs, daily goal progress ring, weekly study activity chart, subject progress cards, today's schedule, upcoming assignments/exams, and smart recommendations.
3. **Subjects & Syllabus (`apps/academics`)**: Subject CRUD with course codes, credits, color tags, and unit-level syllabus completion checklists.
4. **Daily/Weekly Study Planner & Goals (`apps/planner`)**: Time-blocked scheduling with overlap validation plus daily/weekly/subject study goals computed live from logged sessions and tasks.
5. **Tasks & Assignments (`apps/tasks`)**: Priority/status filtering, search, pagination, and POST-protected completion toggles.
6. **Persistent Pomodoro & Study Timer (`apps/timer`)**: Server-persisted `ActiveStudyTimer` (survives refreshes and blocks duplicate active sessions), Pomodoro/Short Break/Long Break modes, manual session logging, and daily/weekly totals.
7. **Exams & Marks (`apps/exams`)**: Exam scheduling and marks entry with percentage, pass/fail, and letter grade calculation.
8. **9-Metric Performance Analytics (`apps/analytics`)**: Chart.js visualizations and JSON APIs for daily/weekly/monthly hours, subject distribution, task completion %, exam trends, goal completion rate, 30-day consistency, and productivity trends.
9. **Notifications & Reminders (`apps/notifications`)**: Automated, deduplicated alerts for assignments due within 48 hours and exams within 7 days.
10. **Notes & Study Resources (`apps/resources`)**: Searchable/pinnable notes plus validated document uploads and external reference links.
11. **Streaks & Achievements (`apps/achievements`)**: Automatic daily streak tracking and unlockable milestone badges.
12. **Rule-Driven Smart Recommendations (`apps/recommendations`)**: Python rule engine evaluating `<40%` exam scores, neglected subjects, overdue tasks, incomplete daily goals, approaching exams, and positive consistency feedback.

## Local Development Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py createsuperuser
.venv\Scripts\python.exe manage.py runserver
```

### Running the Test Suite

```powershell
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test
```

## Production Deployment (PostgreSQL + Render / Railway / Gunicorn)

### 1. Required Environment Variables

| Variable | Example / Description |
| :--- | :--- |
| `DJANGO_SETTINGS_MODULE` | `config.settings.prod` |
| `SECRET_KEY` | Random 50+ character string (`python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`) |
| `ALLOWED_HOSTS` | `studyflow.onrender.com,yourdomain.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://studyflow.onrender.com,https://yourdomain.com` |
| `DATABASE_URL` | `postgresql://user:password@host:5432/study_planner_db` |
| `DB_SSL_REQUIRE` | `True` (set `False` only if local PostgreSQL has no SSL) |
| `SECURE_SSL_REDIRECT` | `True` |

### 2. Deploying on Render (Recommended)
1. Push the repository to GitHub.
2. Create a **PostgreSQL** database on Render and copy its internal `DATABASE_URL`.
3. Create a **Web Service** pointing to your repo:
   - **Build Command**: `./build.sh`
   - **Start Command**: `gunicorn config.wsgi:application`
   - **Health Check Path**: `/health/`
4. Add the environment variables above in the Render dashboard and deploy.

### 3. Deploying on Railway / VPS (Gunicorn + Nginx)
- `Procfile` defines both the `release` migration command and the `web` Gunicorn process.
- Serve `/static/` via WhiteNoise (`CompressedManifestStaticFilesStorage`, already enabled in `config/settings/prod.py`) and configure persistent object storage or volume mount for `/media/` uploads.
