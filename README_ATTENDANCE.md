# Attendance Management

Attendance is implemented on top of the existing Django `Student` and `Batch`
models. It adds sessions and one status per student for each session.

## Database schema

| Model | Fields and relationships |
|---|---|
| `Student` (existing) | Existing profile fields plus nullable, unique `user` link to Django's configured user model |
| `Batch` (existing) | Existing batch fields plus a many-to-many `students` roster |
| `Session` | `id`, `batch` (foreign key), `title`, `session_date`, `created_at` |
| `Attendance` | `id`, `session` (foreign key), `student` (foreign key), `status` (`PRESENT` or `ABSENT`), `marked_at` |

The database enforces a unique `(session, student)` pair. A bulk attendance
request must include exactly one mark for every active student in that batch;
submitting it again updates those marks rather than creating duplicates.

## Authentication and permissions

The API supports JWT bearer tokens and Django session authentication. The
attendance app creates the Django Groups `ADMIN`, `TRAINER`, and `STUDENT` when
migrations run:

- **ADMIN:** Django staff/superuser or member of `ADMIN`; full attendance access.
- **TRAINER:** member of `TRAINER`; can list batches, create sessions, mark
  attendance, read reports, and export.
- **STUDENT:** member of `STUDENT` with a linked `Student.user`; can read only
  their own sessions and attendance. Write and export endpoints are denied.

Link accounts to student profiles and assign groups through Django admin. The
existing Attendance page has no login form; its Axios client reads the JWT
access token from `localStorage` key `accessToken`. A separate login flow must
populate the `sessionStorage` key `accessToken`, or the browser can use an
authenticated Django session. Use an XSS-resilient token strategy appropriate
to your deployment before production; the current UI does not implement login
or token refresh.

## API

All endpoints are under `http://127.0.0.1:8000/api`. JWTs are obtained with
`POST /token/` and sent as `Authorization: Bearer <access>`.

### Obtain a token

`POST /api/token/`

```json
{
  "username": "trainer",
  "password": "your-password"
}
```

The response contains `access` and `refresh` tokens. Refresh with
`POST /api/token/refresh/` and `{"refresh": "<refresh-token>"}`.

### List and create sessions

`GET /api/sessions/?batch=1&month=2026-12` (both filters are optional; month
uses `YYYY-MM`). Returns an array:

```json
[
  {
    "id": 18,
    "batch": 1,
    "batch_name": "AI Foundations",
    "batch_code": "AI-2026-01",
    "title": "Python fundamentals",
    "session_date": "2026-12-05",
    "created_at": "2026-12-05T10:00:00Z"
  }
]
```

`POST /api/sessions/` (ADMIN or TRAINER):

```json
{
  "batch": 1,
  "title": "Python fundamentals",
  "session_date": "2026-12-05"
}
```

### Dashboard summary

`GET /api/attendance/dashboard/?batch=1&month=2026-12`

```json
{
  "average_attendance": 92,
  "total_students": 32,
  "present_students": 29,
  "absent_students": 2
}
```

`average_attendance` is the rounded present percentage across marks in the
selected month. `present_students` and `absent_students` describe the latest
session with marks in that month. `total_students` is the active batch roster.
For a student account, all four values are scoped to that student.

### Attendance report

`GET /api/attendance/report/?batch=1&month=2026-12`

```json
{
  "batch": {
    "id": 1,
    "name": "AI Foundations",
    "batch_code": "AI-2026-01"
  },
  "month": "2026-12",
  "total_sessions": 10,
  "students": [
    {
      "id": 7,
      "name": "Aditi K",
      "classes": 10,
      "present": 9,
      "absent": 1,
      "attendance_percentage": 90
    }
  ]
}
```

`classes` counts sessions in the selected month for which that student has a
mark. Student users receive only their own row.

### Bulk mark attendance

`POST /api/attendance/bulk/` (ADMIN or TRAINER). Include the complete active
roster exactly once:

```json
{
  "session": 18,
  "records": [
    {"student": 7, "status": "PRESENT"},
    {"student": 8, "status": "ABSENT"}
  ]
}
```

Valid statuses are `PRESENT` and `ABSENT`. The response is the saved attendance
record list, including `marked_at`. Repeating a request updates existing marks.

### Export

`GET /api/attendance/export/?batch=1&month=2026-12` (ADMIN or TRAINER) returns
an `.xlsx` workbook containing each student's class count, present/absent
counts, and attendance percentage.

### Batch roster

The existing staff-managed `POST`/`PUT /api/batches/` endpoint accepts a
`students` array of active Student IDs, for example:

```json
{
  "name": "AI Foundations",
  "batch_code": "AI-2026-01",
  "start_date": "2026-12-01",
  "end_date": "2027-01-31",
  "max_students": 30,
  "status": "PLANNED",
  "students": [7, 8]
}
```

Trainers can read batches for the Attendance page filter but cannot modify
batch data.

## Setup

1. Generate a fresh Django key with
   `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
   and configure PostgreSQL and Django values in `backend/.env`:

   ```text
   DB_NAME=lms_db
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=5432
   DJANGO_SECRET_KEY=<generated-value>
   DJANGO_DEBUG=True
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
   ```

2. Install and migrate the backend:

   ```powershell
   cd backend
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

3. In Django admin, create/assign trainer and student Groups, link each Student
   to their Django User, and add students to the existing batches.

4. Install and run the frontend:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

5. Run checks and tests:

   ```powershell
   cd backend
   python manage.py check
   python manage.py test
   cd ..\frontend
   npm run lint
   npm run build
   ```
