from secrets import token_urlsafe
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from enrollment.models import Department, Student, Course, Enrollment
from enrollment.services import enroll_student



class Command(BaseCommand):
    help = "Populate a local development database with fictional demo records."

    def add_arguments(self, parser):
        parser.add_argument("--catalog-only", action="store_true",
                            help="Initialize an empty catalog without creating demo accounts.")

    @transaction.atomic
    def handle(self, *args, **options):
        if options["catalog_only"] and Course.objects.exists():
            return
        demo_password = token_urlsafe(18)
        created_users = []
        departments = {}
        for code, name in [("CSE", "Computer Science"), ("ECE", "Electronics Engineering"),
                           ("MATH", "Mathematics")]:
            departments[code], _ = Department.objects.get_or_create(code=code, defaults={"name": name})

        courses = {}
        for code, name, dept, instructor, capacity, description in [
            ("CS201", "Database Management Systems", "CSE", "Dr. Meera Rao", 6, "SQL, relational design and transactions"),
            ("CS202", "Data Structures", "CSE", "Prof. Arjun Menon", 5, "Lists, trees, graphs and algorithms"),
            ("CS301", "Web Application Development", "CSE", "Dr. Riya Sen", 4, "Backend APIs and web applications"),
            ("CS302", "Operating Systems", "CSE", "Prof. Vikram Shah", 3, "Processes, scheduling and memory"),
            ("EC201", "Digital Electronics", "ECE", "Dr. Kavya Nair", 4, "Logic gates and digital circuits"),
            ("EC302", "Computer Networks", "ECE", "Prof. Dev Kumar", 2, "Protocols and network architecture"),
            ("MA201", "Probability and Statistics", "MATH", "Dr. Leela Das", 5, "Probability, distributions and inference"),
            ("MA202", "Linear Algebra", "MATH", "Prof. Aman Roy", 4, "Vectors, matrices and transformations"),
        ]:
            courses[code], _ = Course.objects.get_or_create(code=code, defaults={
                "name": name, "department": departments[dept], "instructor": instructor,
                "capacity": capacity, "description": description,
            })
        if options["catalog_only"]:
            return
        admin, created = User.objects.get_or_create(username="demo_admin", defaults={
            "email": "admin@example.test", "first_name": "Demo", "last_name": "Admin",
            "is_staff": True, "is_superuser": True,
        })
        if created:
            created_users.append(admin.username)
            admin.set_password(demo_password)
            admin.save(update_fields=["password"])
        elif not admin.is_staff or not admin.is_superuser:
            raise CommandError("The demo_admin username is already in use by a non-admin.")

        profiles = {}
        for username, first, last, roll, dept in [
            ("demo_student", "Aarav", "Sharma", "CSE24001", "CSE"),
            ("demo_maya", "Maya", "Reddy", "CSE24002", "CSE"),
            ("demo_isha", "Isha", "Patel", "ECE24001", "ECE"),
            ("demo_rohan", "Rohan", "Varma", "ECE24002", "ECE"),
            ("demo_anu", "Anu", "Joseph", "MATH24001", "MATH"),
        ]:
            user, created = User.objects.get_or_create(username=username, defaults={
                "first_name": first, "last_name": last, "email": f"{username}@example.test",
            })
            if created:
                created_users.append(user.username)
                user.set_password(demo_password)
                user.save(update_fields=["password"])
            if user.is_staff:
                raise CommandError(f"{username} is already in use by a staff account.")
            profiles[username], _ = Student.objects.get_or_create(user=user, defaults={
                "roll_number": roll, "department": departments[dept],
            })
        for username, codes in {
            "demo_student": ["CS201", "CS202"], "demo_maya": ["CS201", "CS301", "CS302"],
            "demo_isha": ["EC201", "EC302"], "demo_rohan": ["EC302", "CS202"],
            "demo_anu": ["MA201", "MA202"],
        }.items():
            for code in codes:
                student, course = profiles[username], courses[code]
                if not Enrollment.objects.filter(student=student, course=course).exists():
                    try:
                        enroll_student(student, course.pk)
                    except ValidationError as e:
                        self.stdout.write(self.style.WARNING(f"Skipped {code}: {e.messages[0]}"))
        self.stdout.write(self.style.SUCCESS("Demo records ready. Re-running restores missing demo enrollments."))
        self.stdout.write("Student: demo_student | Admin: demo_admin")
        if created_users:
            self.stdout.write(f"Initial password for {created_users}: {demo_password}")
        self.stdout.write("Local development only. Never use these demo passwords on a public deployment.")

