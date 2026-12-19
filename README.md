# EnrollHub | Student Course Enrollment System

A focused educational Django + PostgreSQL project. Students browse courses, enroll and drop courses; administrators manage departments, courses and student profiles through Django Admin and review all enrollments.

**Stack:** Python 3.12, Django 5.2, PostgreSQL, psycopg 3, Django REST Framework, Django templates, HTML and CSS. PostgreSQL is the actual database; no SQLite fallback, React, Node.js or external frontend dependencies.

## 1. Quick start on Windows

### Prerequisites
- Python 3.11+ (tested: 3.12)
- PostgreSQL (tested: 16.2) and pgAdmin 4
- VS Code or another editor
- Optional: Postman

Install PostgreSQL locally if needed. Remember the PostgreSQL user (usually postgres), password and port (usually 5432).

### A. Create the database

In pgAdmin connect to your PostgreSQL server, right-click Databases → Create → Database and name it enrollhub. Alternatively, open Query Tool connected to the existing postgres database and execute once:

```sql
CREATE DATABASE enrollhub;
```

Django creates the tables in Step C; don't manually create the four tables.

### B. Install the dependencies

Extract the archive to Desktop so the folder containing manage.py is Desktop/EnrollHub. Open the folder in VS Code and use its PowerShell terminal.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open .env and replace DB_PASSWORD with your PostgreSQL password. Adjust username/port if different. Do NOT commit .env to GitHub.

```dotenv
DB_NAME=enrollhub
DB_USER=postgres
DB_PASSWORD=your_actual_password
DB_HOST=127.0.0.1
DB_PORT=5432
DJANGO_SECRET_KEY=choose-a-private-random-string
DJANGO_DEBUG=True
```

If py is not installed use python instead. If your password contains a # or spaces, surround its value with quotes.

### C. Migrate, seed and run

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py runserver
```

Migrations create the application and Django support tables. Seeding a fresh database creates 3 departments, 5 students, 8 courses and 11 enrollment records.

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

| Account | Username | Initial password |
|---|---|---|
| Student | demo_student | Printed by seed_demo |
| Administrator | demo_admin | Printed by seed_demo |

Set the Postman collection variable `demo_password` locally to the generated password. Keep it private. **Local demo credentials only.** Never deploy these accounts publicly. Re-running seed_demo restores missing demo enrollments when seats permit, and does not reset existing passwords. Create your own administrator via manage.py createsuperuser if preferred. To stop the dev server, press Ctrl+C.

Linux/macOS: use python3 -m venv .venv, source .venv/bin/activate, pip install -r requirements.txt, cp .env.example .env, and python manage.py ... .

## 2. What to demonstrate

- Student portal: sign in/register, search and filter, see seat counts, enroll/drop courses and view personal current enrollments.
- Admin panel: /admin/ — add/edit/delete courses and departments subject to relationships, manage students, view all current enrollments.
- REST API: /api/courses/, /api/departments/, /api/enrollments/; staff can view /api/students/. Students can POST and DELETE enrollment records. Admin CRUD is provided by Django Admin, not writable REST APIs for all tables.
- In pgAdmin: Servers → server → Databases → enrollhub → Schemas → public → Tables. Right-click Tables → Refresh, then right-click a table → View/Edit Data → All Rows.
- Open docs/queries.sql in the enrollhub Query Tool to demonstrate SQL joins, aggregate results, constraints and indexes.

## 3. Project structure

```text
EnrollHub/
├── manage.py
├── requirements.txt
├── .env.example             # copied to private .env
├── .gitignore
├── README.md
├── config/
│   ├── settings.py          # PostgreSQL and project settings
│   ├── urls.py              # main URL routing
│   └── wsgi.py
├── enrollment/
│   ├── models.py            # four table definitions
│   ├── migrations/          # versioned database schema
│   ├── admin.py             # admin CRUD and record lists
│   ├── forms.py             # student registration
│   ├── services.py          # atomic enroll/drop business logic
│   ├── views.py             # HTML page handlers
│   ├── urls.py              # portal URL patterns
│   ├── serializers.py       # model → JSON/request validation
│   ├── api.py               # REST API views
│   ├── api_urls.py          # REST URL patterns
│   ├── tests.py             # PostgreSQL tests
│   ├── management/commands/seed_demo.py
│   ├── templates/           # login, register, catalog, enrollments
│   └── static/enrollment/styles.css
└── docs/
    ├── BUILD_PLAN.md
    ├── INTERVIEW_GUIDE.md
    ├── queries.sql
    ├── EnrollHub.postman_collection.json
    └── TEST_REPORT.md
```

## 4. Run tests

Django uses a temporary test database, so your PostgreSQL user needs permission to create databases.

```powershell
.\.venv\Scripts\python.exe manage.py test -v 2
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

## 5. Troubleshooting

| Error | Solution |
|---|---|
| Connection refused | Start PostgreSQL and verify host/port. |
| Password authentication failed | Check DB_USER and DB_PASSWORD in .env. |
| Database enrollhub does not exist | Create it in pgAdmin. |
| Relation does not exist | Run migrate and check the database name. |
| ModuleNotFoundError | Install requirements with the same Python executable. |
| No departments on register | Run seed_demo or add departments in Admin. |
| Port 8000 in use | Run manage.py runserver 8001 and use that port. |
| Test database permission denied | Use a local database user with CREATEDB permission. |

## 6. Deliberate scope

Local learning MVP, not production: no semester scheduling, prerequisites, waitlists, email verification, public deployment or token authentication. The service and admin capacity checks enforce seat limits; a raw SQL INSERT could bypass that logic. Unique student/course pairs are enforced at database level independently. Email duplication is checked by the registration form; the database-level account identifiers are unique usernames and roll numbers. For production, use current patched dependencies/database, HTTPS, proper secrets and a production server with verified identities.
