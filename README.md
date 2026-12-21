# Noor AI Labs LMS

Learning Management System with a Django REST backend (`backend/`) and a React + TypeScript frontend (`frontend/`).

## Run locally + demo logins

### Requirements

- Python 3.13
- PostgreSQL (optional: without the `DB_` keys, Django uses a local SQLite file)
- Node.js and npm

### 1. Backend

From the repository root:

```bash
cd backend
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` with these keys (never commit this file; it is in `.gitignore`):

| Key | What it is |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL connection (leave out to use SQLite) |
| `DEMO_PASSWORD` | Password for all demo logins (used by `seed_demo`) |
| `CORS_ALLOWED_ORIGINS` | Optional. Comma-separated frontend URLs (default: `http://localhost:5173,http://127.0.0.1:5173`) |

Then set up the database, load the demo data and start the server:

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

`seed_demo` is safe to run again: it never duplicates data, and it resets the demo passwords to `DEMO_PASSWORD`.
It refuses to touch an existing account that uses a demo username but is not a demo account.

### 2. Frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. In development, `/api` requests are proxied to Django.

Optional keys in `frontend/.env.local`:

| Key | What it is |
|---|---|
| `VITE_DJANGO_SERVER_URL` | Django URL for the dev proxy (default: `http://localhost:8000`) |
| `VITE_API_BASE_URL` | API base URL (default: `/api`) |

### Demo logins

All demo users share the password from `DEMO_PASSWORD`.

| Username | Role | Linked record |
|---|---|---|
| `admin1` | Admin | — |
| `trainer1`, `trainer2` | Trainer | Trainer profile |
| `student1` – `student5` | Student | Student profile |

`seed_demo` also creates:

- **Courses:** Python Fundamentals (published) and Web Development Basics (draft), with 3 lessons each.
- **Batches:** Python Demo Batch (`student1`–`student3`) and Web Demo Batch (`student4`, `student5`).
- **Assignments:** one for each batch.

### Checks

From the repository root:

```bash
(cd frontend && npm run lint && npm run build && npm test && npm run test:batch-date)
(cd backend && source venv/bin/activate && python manage.py test)
```
