# EnrollHub — technical interview guide

## 1. Your 45-second introduction

"EnrollHub is a student course enrollment system built with Python, Django and PostgreSQL. Students register, browse courses, enroll and drop courses. Administrators manage department, student and course records, and view all enrollments. I used four normalized application tables, connected Django to PostgreSQL using psycopg and performed database operations using its ORM. The enrollment table resolves the many-to-many relationship between students and courses. A unique database constraint prevents duplicate registrations; an atomic transaction with row-level locking prevents overbooking. I also built authenticated REST endpoints to demonstrate the backend independently of the UI."

## 2. System architecture

```text
Browser (HTML forms) or Postman (JSON)
                  |
          HTTP GET/POST/DELETE
                  |
             Django URLs
                  |
      +-----------+-------------+
      |                         |
  views.py (HTML)         api.py (REST)
                            serializers.py
      |                         |
      +-----------+-------------+
                  |
      services.py (enroll/drop rules)
                  |
      models.py -> Django ORM
                  |
           psycopg driver
                  |
             PostgreSQL
                  |
    Query results -> View -> HTML or JSON
```

Django uses **MVT** (Model-View-Template):
- Model: a Python class defining a table and fields.
- View: a function/class receiving a request, validating authorization, accessing models and returning responses.
- Template: HTML file containing variables and loops for displaying server data.
- URL configuration maps incoming paths to the correct view.
- DRF serializers convert model values into JSON and validate JSON inputs.

## 3. How Django connects to PostgreSQL

Open config/settings.py. The DATABASES dictionary is:

```python
DATABASES = {"default": {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": os.getenv("DB_NAME", "enrollhub"),
    "USER": os.getenv("DB_USER", "postgres"),
    "PASSWORD": os.getenv("DB_PASSWORD", ""),
    "HOST": os.getenv("DB_HOST", "127.0.0.1"),
    "PORT": os.getenv("DB_PORT", "5432"),
}}
```

| Setting | Meaning |
|---|---|
| ENGINE | Django's PostgreSQL backend |
| NAME | Database containing our tables |
| USER/PASSWORD | Database server login, not website login |
| HOST | Address of the server |
| PORT | TCP port PostgreSQL listens on |

The psycopg driver communicates with PostgreSQL. Django uses the values loaded from .env by python-dotenv. Django opens a connection when an ORM query needs one and manages its lifetime. The end user never directly connects to PostgreSQL.

To prove the connection works, run python manage.py shell:

```python
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("SELECT current_database(), version()")
    print(cursor.fetchone())
```

The result identifies the active database and PostgreSQL version. You can also use pgAdmin Query Tool to execute the same SQL.

## 4. Exact database schema

```text
auth_user  1 ────────── 0..1  students
departments 1 ────────────── N students
departments 1 ────────────── N courses

students 1 ──── N enrollments N ──── 1 courses
                     |
              student_id FK
              course_id FK
              UNIQUE(student_id, course_id)
```

Relationships precisely:
- Auth user 1 : 0-or-1 student profile (one-to-one; admin users don't need student profiles).
- Department 1 : N Students.
- Department 1 : N Courses.
- Student 1 : N Enrollments.
- Course 1 : N Enrollments.
- Student N : M Course using the intermediate enrollments table.

| Table | Column | PostgreSQL data type / constraint |
|---|---|---|
| departments | id | bigint, primary key |
| | code | varchar(12), unique |
| | name | varchar(100), unique |
| students | id | bigint, primary key |
| | user_id | integer, unique foreign key to auth_user.id |
| | roll_number | varchar(30), unique |
| | department_id | bigint, foreign key to departments.id |
| courses | id | bigint, primary key |
| | code | varchar(16), unique |
| | name | varchar(120) |
| | department_id | bigint, foreign key to departments.id |
| | instructor | varchar(100) |
| | capacity | integer, CHECK capacity >= 1 |
| | description | text (may be empty) |
| enrollments | id | bigint, primary key |
| | student_id | bigint, foreign key to students.id |
| | course_id | bigint, foreign key to courses.id |
| | enrolled_at | timestamp with time zone |
| | student_id + course_id | composite unique constraint |

Django's auth_user stores first_name, last_name, email, username and the encoded password hash. Student points to it through a one-to-one field; student details aren't repeated for every enrollment. Four *business* tables does not mean there are only four tables in the database.

### Why PostgreSQL instead of MongoDB?

Our data is structured and relational. Each course belongs to a department, and many students enroll in many courses. PostgreSQL's joins, constraints, aggregation and transactions are ideal for enforcing consistency here.

### Why a separate enrollment table?

One student can register for many courses; one course can contain many students. The intermediate table supports these associations and records the registration timestamp. It prohibits duplicates using a unique combination of student_id and course_id.

### Normalization

Departments, students, courses and enrollments are separate, so department names and course details aren't copied to every enrollment. Derived enrollment totals aren't stored: calculate them from rows. This avoids inconsistent counts. A separate instructor table is deliberately out of scope for this small MVP.

### Foreign keys and deletion

Foreign keys ensure referenced records exist. PROTECT on department links blocks deletion of departments with students/courses. Django ORM's CASCADE behavior on enrollment's student and course FKs deletes dependent enrollments when the parent is deleted via Django. Raw SQL deletes do not necessarily follow Django's ORM cascade semantics.

## 5. From Python model to SQL table

Open enrollment/models.py and enrollment/migrations/0001_initial.py.

- python manage.py makemigrations generates migrations from changes to model definitions.
- python manage.py migrate applies pending migrations to PostgreSQL.
- python manage.py showmigrations displays which migrations are applied.
- python manage.py sqlmigrate enrollment 0001 displays the generated SQL.

The migration is versioned code describing schema changes. db_table explicitly gives each business table its friendly name (e.g. courses).

## 6. Explain the complete enrollment flow

1. A student logs in. Django verifies the encoded password and stores session data server-side; the browser receives a session cookie.
2. The dashboard view loads courses, departments and registration counts from PostgreSQL.
3. Clicking Enroll submits an HTTP POST containing the course ID in the URL and a CSRF token.
4. enrollment/urls.py routes /courses/<course_id>/enroll/ to the enroll view.
5. login_required checks authentication; require_POST rejects a mutating GET. The view verifies a student profile and non-staff role.
6. The view calls enroll_student(student, course_id) in services.py.
7. The transaction begins. Django locks the selected PostgreSQL course row.
8. The service checks whether the pair exists and counts existing rows for this course.
9. If space remains, ORM inserts a row into enrollments; the transaction commits.
10. The view redirects to the dashboard. A new GET query recomputes seat counts; the newly registered course displays the Enrolled status.
11. Rerun SELECT * FROM enrollments in pgAdmin to see the inserted record.

Actual service:

```python
@transaction.atomic
def enroll_student(student, course_id):
    course = Course.objects.select_for_update().get(pk=course_id)
    if Enrollment.objects.filter(student=student, course=course).exists():
        raise ValidationError("You are already enrolled in this course.")
    if Enrollment.objects.filter(course=course).count() >= course.capacity:
        raise ValidationError("This course is full.")
    return Enrollment.objects.create(student=student, course=course)
```

The unique constraint is the final duplicate guard. Row locking serializes competing calls to this service for the same course. On failure, the atomic transaction rolls back. A student's drop operation locks the course and deletes only the student's own row.

## 7. Displaying tables and ORM

Dashboard view fetches related departments and annotates courses with enrollment counts. It passes those objects into dashboard.html as template context.

Example template:

```django
{% for course in courses %}
<tr>
    <td>{{ course.name }}</td>
    <td>{{ course.department.name }}</td>
    <td>{{ course.enrolled_count }}/{{ course.capacity }}</td>
</tr>
{% endfor %}
```

For the staff enrollment list, select_related retrieves joined student, user, course and department data. This helps avoid N+1 queries. API views instead return data serialized to JSON.

| ORM statement | Approximate SQL equivalent |
|---|---|
| Course.objects.all() | SELECT * FROM courses |
| Course.objects.get(pk=1) | SELECT ... FROM courses WHERE id=1 |
| Course.objects.filter(name__icontains="data") | SELECT ... WHERE name ILIKE '%data%' (or an equivalent case-insensitive expression) |
| Enrollment.objects.filter(course_id=1).count() | SELECT COUNT(*) FROM enrollments WHERE course_id=1 |
| Enrollment.objects.create(student_id=1, course_id=2) | INSERT INTO enrollments (...) VALUES (...) |
| Enrollment.objects.filter(id=1).delete() | DELETE FROM enrollments WHERE id=1 (with ORM deletion semantics) |

Do not bypass the service with direct write statements during demos; use the portal or API to ensure capacity validation.

Django shell demonstration:

```python
from enrollment.models import Course
from django.db.models import Count
q = Course.objects.select_related("department").annotate(
    enrolled_count=Count("enrollments")).order_by("code")
print(q.query)
list(q.values("code", "name", "enrolled_count"))
```

Run docs/queries.sql for real SQL corresponding to the ORM results.

## 8. REST API

All endpoints require authentication (browser session or Basic Auth for local Postman demo). List responses use pagination, returning count, next, previous and results.

| Method / URL | Function |
|---|---|
| GET /api/departments/ | List departments |
| GET /api/courses/ | List courses including department and seats left |
| GET /api/courses/{id}/ | Course details |
| GET /api/students/ | Staff-only student directory |
| GET /api/enrollments/ | Own registrations as student, all records as staff |
| POST /api/enrollments/ | Enroll self; JSON body {"course":3}, replace 3 with real course ID |
| GET /api/enrollments/{id}/ | View accessible enrollment |
| DELETE /api/enrollments/{id}/ | Student drops their own enrollment |

Status codes: 200 success, 201 created, 204 deleted, 400 invalid input, 403 forbidden/unauthenticated session-first API, 404 not found/inaccessible record, 409 duplicate/full course. Other course/department/student edits occur in Django Admin, not REST endpoints.

Import the Postman collection. Make sure you use a course ID with available seats, and set enrollment_id to the ID from the POST response. For local demonstration only, Basic Auth uses demo credentials. Never send Basic Auth over public plain HTTP; use HTTPS for deployed systems.

## 9. Authentication and authorization

- Authentication = verifying identity using the built-in User model and password hashing.
- Authorization = deciding what the identity may do. Student sees own enrollments; administrator can manage records and view all registrations.
- Django forms use CSRF tokens; session-authenticated unsafe API requests are CSRF protected.
- ORM parameterization reduces SQL injection risk when used correctly.
- Form input and API serializers validate request data; DB constraints guarantee certain invariants.
- Enrollment admin is view-only to avoid circumventing service capacity checks.
- Environment variables keep the DB password and secret key out of source code.

## 10. Important interview questions

**What is a queryset?** A lazy representation of a database query; evaluation occurs when iterated, converted to a list or otherwise consumed.

**select_related vs prefetch_related?** select_related SQL-joins single-valued FKs/one-to-one relations. prefetch_related performs separate queries and combines results, useful for many-valued relations. The project uses select_related and COUNT aggregation.

**What is the difference between PK and FK?** The PK uniquely identifies a row; the FK references a valid row in another table, enforcing referential integrity.

**What indexes are created?** PostgreSQL uses indexes for primary-key and unique constraints; Django creates foreign-key indexes by default. These help joins/filtering at storage/write cost. No performance claim is based on this tiny demo.

**INNER JOIN vs LEFT JOIN?** INNER JOIN returns matching rows; LEFT JOIN preserves left rows with no match. That makes LEFT JOIN useful for showing all courses including courses with zero enrollments.

**Why do you use COUNT and GROUP BY?** To compute currently enrolled students per course without storing a redundant count.

**What happens if two students try to take the final seat?** Each request locks the same course row. The second waits until the first completes; after the first commits, the second sees the updated count and refuses the enrollment. The real PostgreSQL concurrency test validates this.

**ACID?** Atomicity = all or nothing; Consistency = valid constraints; Isolation = competing transactions do not corrupt the result; Durability = committed changes persist according to database configuration.

**How do you prevent duplicates?** Service pre-check for clear feedback, plus a unique student/course pair in the database. Duplicate registrations cannot be persisted.

**What is Django REST Framework?** A Django toolkit for building APIs with serializers, authentication, permissions, pagination and reusable API views.

**What would you add in production?** Verified student identity, proper HTTPS deployment, least-privilege users, better role/permissions design, semesters, course prerequisites, enrollment windows, waitlist, paginated HTML tables, realistic performance tests. These are not implemented in the MVP.

## 11. Ten-minute live demo

| Time | Show | Explain |
|---|---|---|
| 0:00–0:45 | Login | Problem and stack |
| 0:45–1:30 | Student portal | Catalog, filters, available seats |
| 1:30–2:30 | pgAdmin | Four business tables plus auth_user, PK/FK |
| 2:30–3:30 | Enroll in an open course | POST, rules, counts |
| 3:30–4:30 | Execute SQL query 6 and 7 | Joined result and aggregation |
| 4:30–5:15 | Drop newly enrolled course | Atomic deletion and released seat |
| 5:15–6:15 | Admin | Manage course, student and department records |
| 6:15–7:00 | Authenticated REST API | JSON and permissions |
| 7:00–8:00 | settings.py and .env.example | Database connection, psycopg |
| 8:00–9:00 | models.py, services.py | Constraints, transaction and locks |
| 9:00–10:00 | tests.py and report | Validation, concurrency and scope |

Before your demo: run PostgreSQL and Django, load demo data once, open pgAdmin Query Tool, keep code files ready. Avoid displaying your real .env password. Sign out between student and admin sessions or use separate browser profiles.
