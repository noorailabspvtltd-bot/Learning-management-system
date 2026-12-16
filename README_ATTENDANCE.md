# LMS Attendance

The repository contains one Django project and one React application. Trainer attendance and the student attendance portal share the existing `attendance` app and the existing `Student` and `Batch` models.

## Repository structure

```text
backend/
  config/       Django project
  attendance/   Trainer and student attendance APIs
  students/     Existing student model used by attendance
  batches/      Existing batch model and APIs used by attendance
frontend/
  src/pages/attendance/  Trainer and student attendance pages
```

## Backend

From `backend`, create and activate a virtual environment, then install dependencies and run migrations:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Create batches, sessions, and attendance using the existing APIs or Django admin. Student records are provided by the existing `Student` model. To allow student portal access, link a Django user to a `Student` by creating a `StudentPortalProfile` in Django admin. Each profile has a unique student number and exactly one user/student link.

### Trainer APIs

Attendance API paths include:

- `/api/batches/`
- `/api/attendance/dashboard`
- `/api/attendance/report`
- `/api/attendance/bulk`
- `/api/attendance/export`
- `/api/sessions/`

### Student APIs

Student data endpoints require an authenticated user linked through `StudentPortalProfile`; each response is scoped to that student's batches and attendance records.

| Endpoint | Response |
| --- | --- |
| `GET /api/attendance/auth/csrf/` | CSRF token for session login |
| `POST /api/attendance/auth/login/` | Session login |
| `POST /api/attendance/auth/logout/` | Session logout |
| `GET /api/attendance/auth/me/` | Student name and student number |
| `GET /api/attendance/summary/` | Completed class totals and attendance counts |
| `GET /api/attendance/calendar/?year=YYYY&month=M` | Daily attendance, unmarked, and upcoming sessions |
| `GET /api/attendance/coursewise/` | Paginated attendance totals by batch |
| `GET /api/attendance/session-wise/` | Paginated records; supports date, batch/course, and status filters |
| `GET /api/attendance/monthly-report/?year=YYYY&month=M` | Monthly totals and previous-month comparison |
| `GET /api/attendance/recent/?limit=5` | Latest marked sessions (limit 1–20) |
| `GET /api/attendance/records/` | Paginated, read-only student-scoped records |
| `GET /api/attendance/export/?format=csv` | CSV, XLSX, or PDF report |

Use `page` and `page_size` for paginated student endpoints; page size is capped at 100. Attendance statuses include present, late, absent, and excused. Since the existing `Session` model has no class times, student-facing record responses keep the earlier API fields but return null times and a zero duration.

## Frontend

From `frontend`:

```powershell
npm install
npm run dev
npm test
npm run lint
npm run build
```

The trainer attendance page remains at `/attendance`. Student attendance is available at `/attendance/student` and from **My Attendance** in the existing navigation. The Vite development server proxies `/api` to `http://127.0.0.1:8000`; set `VITE_API_BASE_URL` when using a different API origin.

## Verification

From `backend`, run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, and `python manage.py test attendance`.
