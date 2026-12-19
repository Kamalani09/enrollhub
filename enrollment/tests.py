from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import connection, connections, IntegrityError, transaction
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from rest_framework.test import APIClient
from .models import Department, Student, Course, Enrollment
from .services import enroll_student, drop_course

def make_student(department, username):
    user = User.objects.create_user(username=username, password="strongLocal123!")
    return Student.objects.create(user=user, roll_number=username.upper(), department=department)

class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.department = Department.objects.create(code="CSE", name="Computer Science")
        cls.course = Course.objects.create(code="CS101", name="Database Systems",
                                           department=cls.department, instructor="Test Instructor", capacity=1)
        cls.student = make_student(cls.department, "student1")
        cls.other = make_student(cls.department, "student2")
        cls.admin = User.objects.create_superuser("admin", "admin@example.test", "pass-test-123!")

    def test_profile_limits_changes(self):
        self.client.force_login(self.student.user)
        url = reverse("profile")
        data = dict(first_name="Mira", email="Mira@example.org", is_staff="on",
                    username="changed", roll_number="CHANGED")
        self.assertRedirects(self.client.post(url, data), url)
        self.student.refresh_from_db()
        self.assertEqual(self.student.user.email, "mira@example.org")
        self.assertEqual(self.student.user.first_name, "Mira")
        self.assertFalse(self.student.user.is_staff)
        self.assertEqual(self.student.user.username, "student1")
        self.assertEqual(self.student.roll_number, "STUDENT1")
        self.client.force_login(self.other.user)
        self.assertContains(self.client.post(url, data), "already registered")

    def test_history_is_private_and_keeps_drops(self):
        url = reverse("history")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.student.user)
        for action in ("enroll", "drop", "enroll"):
            self.client.post(reverse(action, args=[self.course.pk]))
        response = self.client.get(url)
        self.assertContains(response, self.course.name, count=3)
        self.assertContains(response, "Dropped")
        self.client.force_login(self.other.user)
        self.assertNotContains(self.client.get(url), self.course.name)

    def test_login_and_register_load_password_controls(self):
        for name in ("login", "register"):
            self.assertContains(self.client.get(reverse(name)), "enrollment/password.js")

    def test_login_required(self):
        self.assertRedirects(self.client.get(reverse("dashboard")), "/accounts/login/?next=/")

    def test_dashboard_search_filter_and_post_enrollment(self):
        self.client.force_login(self.student.user)
        response = self.client.get(reverse("dashboard"), {"q": "Database", "department": self.department.pk})
        self.assertContains(response, self.course.name)
        self.assertNotContains(self.client.get(reverse("dashboard"), {"q": "zzzz"}), self.course.name)
        self.assertEqual(self.client.get(reverse("enroll", args=[self.course.pk])).status_code, 405)
        self.client.post(reverse("enroll", args=[self.course.pk]))
        self.assertTrue(Enrollment.objects.filter(student=self.student, course=self.course).exists())
        self.assertContains(self.client.get(reverse("enrollment_list")), self.course.name)

    def test_open_seat_filter_with_search_and_department(self):
        self.client.force_login(self.student.user)
        filters = {"q": "Database", "department": self.department.pk, "open": "1"}
        self.assertContains(self.client.get(reverse("dashboard"), filters), self.course.name)
        enroll_student(self.other, self.course.pk)
        response = self.client.get(reverse("dashboard"), filters)
        self.assertNotContains(response, self.course.name)
        self.assertContains(response, "Show all courses")
        self.assertContains(self.client.get(reverse("dashboard")), self.course.name)

    def test_duplicate_enrollment_and_capacity(self):
        enroll_student(self.student, self.course.pk)
        with self.assertRaisesMessage(ValidationError, "already enrolled"):
            enroll_student(self.student, self.course.pk)
        with self.assertRaisesMessage(ValidationError, "course is full"):
            enroll_student(self.other, self.course.pk)

    def test_drop_releases_seat(self):
        enroll_student(self.student, self.course.pk)
        drop_course(self.student, self.course.pk)
        enroll_student(self.other, self.course.pk)
        self.assertEqual(Enrollment.objects.get().student, self.other)

    def test_unique_database_constraint(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(student=self.student, course=self.course)

    def test_positive_capacity_constraint(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Course.objects.filter(pk=self.course.pk).update(capacity=0)

    def test_student_registration(self):
        response = self.client.post(reverse("register"), {
            "username": "new_student", "first_name": "New", "last_name": "Student",
            "email": "new@example.test", "roll_number": "cse99", "department": self.department.pk,
            "password1": "SecurePassABC!123", "password2": "SecurePassABC!123",
        })
        self.assertRedirects(response, reverse("dashboard"))
        student = Student.objects.get(roll_number="CSE99")
        self.assertTrue(student.user.check_password("SecurePassABC!123"))
        self.assertNotEqual(student.user.password, "SecurePassABC!123")

    def test_student_api_scope(self):
        record = enroll_student(self.student, self.course.pk)
        api = APIClient()
        api.force_authenticate(self.other.user)
        self.assertEqual(api.get(reverse("api_enrollments")).data["count"], 0)
        self.assertEqual(api.delete(reverse("api_enrollment", args=[record.pk])).status_code, 404)
        self.assertEqual(api.get(reverse("api_students")).status_code, 403)
        self.assertTrue(Enrollment.objects.filter(pk=record.pk).exists())

    def test_api_enroll_duplicate_full_delete(self):
        api = APIClient()
        api.force_authenticate(self.student.user)
        endpoint = reverse("api_enrollments")
        first = api.post(endpoint, {"course": self.course.pk}, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(api.post(endpoint, {"course": self.course.pk}, format="json").status_code, 409)
        api.force_authenticate(self.other.user)
        self.assertEqual(api.post(endpoint, {"course": self.course.pk}, format="json").status_code, 409)
        self.assertEqual(api.get(reverse("api_courses")).data["results"][0]["seats_left"], 0)
        api.force_authenticate(self.student.user)
        self.assertEqual(api.delete(reverse("api_enrollment", args=[first.data["id"]])).status_code, 204)
        self.assertEqual(api.get(reverse("api_courses")).data["results"][0]["seats_left"], 1)
        self.assertEqual(list(self.student.history.values_list("action", flat=True)),
                         ["dropped", "enrolled"])
        self.assertFalse(self.other.history.exists())

    def test_admin_visibility_and_permission(self):
        record = enroll_student(self.student, self.course.pk)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("dashboard")), "Course administration")
        self.assertContains(self.client.get(reverse("enrollment_list")), self.student.roll_number)
        api = APIClient()
        api.force_authenticate(self.admin)
        self.assertEqual(api.get(reverse("api_students")).data["count"], 2)
        self.assertEqual(api.get(reverse("api_enrollments")).data["count"], 1)
        self.assertEqual(api.delete(reverse("api_enrollment", args=[record.pk])).status_code, 403)
        self.assertEqual(api.post(reverse("api_enrollments"), {"course": self.course.pk}).status_code, 403)

    def test_student_cannot_use_admin(self):
        self.client.force_login(self.student.user)
        self.assertEqual(self.client.get(reverse("admin:enrollment_course_changelist")).status_code, 302)

    def test_admin_cannot_reduce_capacity_below_enrollment(self):
        self.course.capacity = 2
        self.course.save()
        enroll_student(self.student, self.course.pk)
        enroll_student(self.other, self.course.pk)
        self.client.force_login(self.admin)
        response = self.client.post(reverse("admin:enrollment_course_change", args=[self.course.pk]), {
            "code": self.course.code, "name": self.course.name, "department": self.department.pk,
            "instructor": self.course.instructor, "capacity": 1, "description": "", "_save": "Save"
        })
        self.assertContains(response, "Capacity cannot be less than current enrollment.")
        self.course.refresh_from_db()
        self.assertEqual(self.course.capacity, 2)

class ConcurrencyTests(TransactionTestCase):
    def test_two_students_compete_for_last_seat(self):
        self.assertEqual(connection.vendor, "postgresql", "This is a real PostgreSQL concurrency test")
        dept = Department.objects.create(code="CSE", name="Computer Science")
        course = Course.objects.create(code="CS100", name="SQL", department=dept, instructor="Demo", capacity=1)
        students = [make_student(dept, "racer1"), make_student(dept, "racer2")]
        barrier = Barrier(2)

        def attempt(student_pk):
            try:
                student = Student.objects.get(pk=student_pk)
                barrier.wait(timeout=10)
                enroll_student(student, course.pk)
                return "success"
            except ValidationError:
                return "full"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, [student.pk for student in students]))
        self.assertCountEqual(results, ["success", "full"])
        self.assertEqual(Enrollment.objects.filter(course=course).count(), 1)

class HostedCatalogTests(TestCase):
    def test_only_seed_empty_catalog_without_accounts(self):
        from django.core.management import call_command
        call_command("seed_demo", catalog_only=True)
        self.assertEqual(Course.objects.count(), 8)
        self.assertFalse(User.objects.exists())
        Course.objects.first().delete()
        call_command("seed_demo", catalog_only=True)
        self.assertEqual(Course.objects.count(), 7)
