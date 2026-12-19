# EnrollHub test report

**Tested:** 19 December 2026, isolated Linux development environment.  
**Database:** PostgreSQL 16.2, psycopg 3.3.10. **Python:** 3.12.16. **Django:** 5.2.20.  
The local test PostgreSQL instance used an isolated temporary cluster on port 55432; the distributable config defaults to the standard local PostgreSQL port 5432.

| Check | Result |
|---|---|
| Apply Django migrations to PostgreSQL | PASS |
| Django system check | PASS, 0 issues |
| Migration consistency dry run | PASS, no changes detected |
| Seed demo dataset | PASS: 3 departments, 5 students, 8 courses, 11 enrollments |
| Automated Django integration and concurrency tests | PASS, 13 of 13 |
| PostgreSQL SQL script | PASS, all 12 query sections ran with no SQL errors |
| Actual HTTP endpoint flow | PASS: session login, dashboard, CSRF form enrollment, count increases, joined enrollment list, drop, count restored, logout, admin dashboard, authorized/forbidden REST access |
| Static stylesheet served | PASS |
| Graphical browser screenshot / visual inspection | Not completed: Chromium wrapper present, actual browser executable missing in development environment |
| Installed and executed on user's Windows computer | Not performed: code created and tested in cloud Linux workspace; Windows instructions included for local installation |

## Verified automated tests

- Login required
- Course search/filter and POST-only enrollment
- Duplicate enrollment and full capacity protection
- Drop releases seat
- PostgreSQL unique pair constraint
- Positive capacity check constraint
- Student account registration and hashed password
- Student API scope and admin-only directory
- API create/duplicate/full/delete behavior
- Staff visibility and staff enrollment restriction
- Student cannot use Django Admin
- Admin cannot reduce capacity below current enrollment
- Two concurrent transactions competing for the final seat: one success, one rejection; exactly one database row.

Tests ran on a real PostgreSQL test database, rather than SQLite. This is a local learning MVP and not a production security or load test.
