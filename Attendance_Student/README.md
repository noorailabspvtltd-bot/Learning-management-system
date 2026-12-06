# LMS Student Attendance

A standalone attendance dashboard with a Django REST API and a React/TypeScript client. Student-facing endpoints use Django session authentication and always scope records to the signed-in student's profile.

## Architecture

```text
backend/
  config/                 Django settings, root URL configuration, ASGI/WSGI
  attendance/             data models, admin, serializers, filters, API, tests
frontend/
  src/features/attendance/ page, API client, types, hook, components, tests
```

### Data and attendance rules

- `StudentProfile` is one-to-one with Django's configured user model.
- `Enrollment` relates a profile to a course and is unique per student/course.
- `ClassSession` belongs to a course and stores its date and start/end times.
- `AttendanceRecord` relates a student to a class session and stores status, remarks, marker, and timestamps.
- The database enforces one attendance record per student/date. Validation also requires an active enrollment and a matching session date.
- Total classes are completed sessions for the student's active enrollments (future sessions are excluded). Present/late/absent counts include marked records. The percentage is present divided by completed classes; unmarked completed sessions are not treated as absent. The calendar distinguishes **Unmarked** completed sessions from **Upcoming** scheduled sessions.

Staff create student profiles, courses, enrollments, sessions, and attendance records using Django admin. The admin records the staff user in `marked_by`.

### API

Attendance data endpoints require an authenticated session and a student profile; every query is scoped by `request.user.student_profile`. CSRF bootstrap and login are the public authentication endpoints.

| Endpoint | Response |
| --- | --- |
| `GET /api/attendance/summary/` | Scheduled total, present/late/absent counts, present percentage |
| `GET /api/attendance/calendar/?year=YYYY&month=M` | Each day as present, late, absent, unmarked, or no class |
| `GET /api/attendance/coursewise/` | Paginated enrollment course totals and percentages |
| `GET /api/attendance/session-wise/` | Paginated records; supports `date_after`, `date_before`, `course`, and `status` |
| `GET /api/attendance/monthly-report/?year=YYYY&month=M` | Selected month and previous-month comparison |
| `GET /api/attendance/recent/?limit=5` | Latest marked records (limit 1–20) |
| `GET /api/attendance/export/?format=csv` (or `xlsx` / `pdf`) | Download report; optional `year` and `month` select a month |
| `GET /api/attendance/records/` | Paginated, read-only record ViewSet; supports the same filters |
| `GET /api/attendance/auth/csrf/` | CSRF token for session login |
| `POST /api/attendance/auth/login/` | Session login: `{"username":"…","password":"…"}` |
| `GET /api/attendance/auth/me/` | Authenticated student's display name and student number |

Use `page` and `page_size` on paginated list endpoints; page size is capped at 100. The export endpoint is bounded by the selected month when both month parameters are supplied.

## Local setup

### Backend

Python 3.11+ is recommended. From `backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The default local database is SQLite so the module can be evaluated without a PostgreSQL server. To use PostgreSQL, set the `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` variables documented in `backend/.env.example` before starting Django. Set a strong `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, and production host/origin allowlists before deployment.

In Django admin (`/admin/`), create courses and student profiles, enroll profiles in courses, add class sessions, and mark attendance. The student profile's linked user signs in to the frontend.

### Frontend

From `frontend`:

```powershell
npm install
npm run dev
npm test
npm run build
```

The Vite development server proxies `/api` to `http://127.0.0.1:8000`; set `VITE_API_BASE_URL` when using a different API origin. The API's `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` must include the frontend origin. The dashboard signs in through Django session auth and sends credentials with API requests.

### Verification

From `backend`:

```powershell
python manage.py test attendance
python manage.py check
```

From `frontend`, run `npm test` and `npm run build`.
