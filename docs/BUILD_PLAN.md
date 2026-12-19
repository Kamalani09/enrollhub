# EnrollHub — implementation plan

## Goal
Produce a working, explainable Django/PostgreSQL backend with a minimal server-rendered frontend. Prioritize understanding every request and relationship over adding features.

| Phase | Output | Learning goal |
|---|---|---|
| 1. Requirements | Student and administrator roles | Map features to entities |
| 2. Database | Four models, PK/FK and constraints | Relational schema, normalization |
| 3. Setup | Django project, psycopg, environment variables | Database connection |
| 4. Migrations | Version-controlled initial schema | Models become tables |
| 5. Authentication | Django User and student profile | Identity and permissions |
| 6. Service | Atomic enrollment and drop | Validation, transactions, row locks |
| 7. Portal | Login, registration, catalog, enrollment table, admin | MVT and HTTP |
| 8. REST | Authenticated list, create and delete | JSON, serializers, status codes |
| 9. Demo | Fictional data including a full course | Success/error examples |
| 10. Verification | Migrations, tests and direct PostgreSQL queries | Reproducibility |
| 11. Preparation | Interview guide and demo script | Clear technical explanation |

## Requirements
- Student can register, log in, filter courses, enroll if seats remain, drop and view personal enrollments.
- Admin can manage departments, student profiles and courses and see all enrollments.
- Duplicate pairs are prohibited by a unique constraint; concurrent enrollment requests must not overbook.
- Students cannot access other students' enrollment details.
- PostgreSQL is the actual development/test database.

## Completion criteria
Database migrations work, core flows pass PostgreSQL tests, seeded demo data and SQL queries are included, and the source is portable to Windows with Python and PostgreSQL installed.
