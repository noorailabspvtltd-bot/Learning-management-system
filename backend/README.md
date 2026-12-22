# Student Management Module

Part of the Learning Management System (LMS). This module handles student records: add, view, update, delete, search and pagination.

**Branch:** `feature/student-management`
**Status:** Backend API complete. Frontend in progress.

## Tech Stack

- Backend: Python 3.13, Django, Django REST Framework
- Database: PostgreSQL
- Frontend: React + TypeScript + Tailwind CSS (in progress)

## Student Model

| Field | Type | Notes |
|---|---|---|
| id | Integer | Primary key (use this for foreign keys in other modules) |
| first_name | String | Required |
| last_name | String | Required |
| email | Email | Required, unique |
| phone | String | Optional |
| date_of_birth | Date | Optional |
| gender | String | Optional |
| address | Text | Optional |
| enrollment_date | Date | Set automatically |
| is_active | Boolean | Default: true |
| created_at / updated_at | DateTime | Set automatically |

## API Endpoints

Base URL: `http://127.0.0.1:8000/api`

| Action | Method | Endpoint |
|---|---|---|
| List students (paginated, 10 per page) | GET | `/students/` |
| Search by name or email | GET | `/students/?search=faizan` |
| Add a student | POST | `/students/` |
| View a student | GET | `/students/{id}/` |
| Update a student | PUT / PATCH | `/students/{id}/` |
| Delete a student | DELETE | `/students/{id}/` |

### Batch API

| Action | Method | Endpoint |
|---|---|---|
| List batches (paginated, 10 per page) | GET | `/batches/` |
| Create a batch | POST | `/batches/` |
| View a batch | GET | `/batches/{id}/` |
| Edit a batch | PUT / PATCH | `/batches/{id}/` |
| Delete a batch | DELETE | `/batches/{id}/` |

Batch endpoints require an authenticated staff or superuser session. New batches may start as `PLANNED` or `ONGOING`; ongoing batches cannot be deleted. Status transitions are `PLANNED → ONGOING or CANCELLED` and `ONGOING → COMPLETED or CANCELLED`; `COMPLETED` and `CANCELLED` are terminal. Capacity must be between 1 and 500 students, and the end date must be on or after the start date.

Batch API access uses Django's existing session authentication. Sign in through the Django admin at `/admin/` with an existing staff account; this frontend does not provide a login or registration flow.

Students can be enrolled in batches through the `batches` array of batch IDs on
the student API. Batch and course options are available at `/batches/` and
`/courses/`. Assignments reference one course and one or more batches; their
`total_students` value is calculated from the distinct students enrolled in
those batches.

The assignment link migration preserves existing assignments and links them to
matching `PracticeCourse` and `Batch` records where the legacy labels map
unambiguously. It does not create batches. Labels without an existing demo
record are retained internally until `python manage.py seed_demo` creates the
demo records and resolves the known mappings. Historical manually entered
student totals are dropped; current totals use distinct active students in the
linked batches. Assignments with blank legacy course labels remain unlinked
with no batches; the migration prints their IDs as a warning.

## Local Setup

### 1. Clone and switch to the branch

```bash
git clone <repo-url>
cd Learning-management-system
git checkout feature/student-management
```

### 2. Create the database

Create an empty PostgreSQL database named `lms_db` (for example in pgAdmin).

### 3. Backend

```bash
cd backend
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a file `backend/.env` (never commit this file):

```
DB_NAME=lms_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
DJANGO_SECRET_KEY=replace-with-a-generated-secret-key
```

Replace the `DJANGO_SECRET_KEY` placeholder with a long, random value that you keep private. Do not commit `backend/.env`.

Then run:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/api/students/ to test the API.

## Folder Structure

```
backend/
  config/      Django project settings and main URLs
  students/    Student app (models, serializers, views, urls)
  manage.py
  requirements.txt
```

## Notes for Other Modules

Course batches link to students with a many-to-many relationship. Assignment
submissions continue to reference students with a foreign key.
