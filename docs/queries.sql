-- Connect pgAdmin Query Tool to the enrollhub database.

-- 1. Confirm the connection.
SELECT current_database(), current_user, version();

-- 2. List actual tables.
SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;

-- 3. Inspect schema.
SELECT table_name, column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'public'
 AND table_name IN ('departments', 'students', 'courses', 'enrollments')
ORDER BY table_name, ordinal_position;

-- 4. Display all four core tables.
SELECT * FROM departments ORDER BY id;
SELECT * FROM students ORDER BY id;
SELECT * FROM courses ORDER BY code;
SELECT * FROM enrollments ORDER BY enrolled_at DESC;

-- 5. Joined student profiles; deliberately do not select authentication passwords.
SELECT s.id, s.roll_number, u.first_name, u.last_name, d.name AS department
FROM students s
JOIN auth_user u ON s.user_id = u.id
JOIN departments d ON s.department_id = d.id
ORDER BY s.roll_number;

-- 6. Staff enrollment table using JOINs.
SELECT e.id AS enrollment_id, s.roll_number,
       CONCAT(u.first_name, ' ', u.last_name) AS student_name,
       c.code AS course_code, c.name AS course_name,
       d.name AS course_department, e.enrolled_at
FROM enrollments e
JOIN students s ON e.student_id = s.id
JOIN auth_user u ON s.user_id = u.id
JOIN courses c ON e.course_id = c.id
JOIN departments d ON c.department_id = d.id
ORDER BY e.enrolled_at DESC;

-- 7. Course counts: LEFT JOIN keeps courses with no registrations.
SELECT c.id, c.code, c.name, c.capacity, COUNT(e.id) AS enrolled,
       c.capacity - COUNT(e.id) AS seats_left
FROM courses c
LEFT JOIN enrollments e ON e.course_id = c.id
GROUP BY c.id, c.code, c.name, c.capacity
ORDER BY c.code;

-- 8. Full courses (HAVING filters aggregated results).
SELECT c.code, c.name, c.capacity, COUNT(e.id) AS enrolled
FROM courses c LEFT JOIN enrollments e ON e.course_id = c.id
GROUP BY c.id, c.code, c.name, c.capacity
HAVING COUNT(e.id) >= c.capacity;

-- 9. Demo student's course list.
SELECT e.id, c.code, c.name, e.enrolled_at
FROM enrollments e JOIN students s ON e.student_id = s.id
JOIN courses c ON e.course_id = c.id
WHERE s.roll_number = 'CSE24001'
ORDER BY e.enrolled_at DESC;

-- 10. Primary, foreign, unique and check constraints.
SELECT conrelid::regclass AS table_name, conname AS constraint_name,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE conrelid IN ('departments'::regclass, 'students'::regclass,
                   'courses'::regclass, 'enrollments'::regclass)
ORDER BY table_name, constraint_name;

-- 11. Indexes created with schema/migrations.
SELECT tablename, indexname, indexdef FROM pg_indexes
WHERE schemaname = 'public'
 AND tablename IN ('departments', 'students', 'courses', 'enrollments')
ORDER BY tablename, indexname;

-- 12. Execution plan (tiny demo tables may use a sequential scan).
EXPLAIN SELECT * FROM enrollments WHERE course_id = 1;

-- Important: enroll/drop through portal or API, not arbitrary SQL writes.
-- This ensures the course capacity business rule and locking service run.
