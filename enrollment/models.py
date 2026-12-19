from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=12, unique=True)

    class Meta:
        db_table = "departments"
        ordering = ["name"]

    def __str__(self):
        return f"{self.code} — {self.name}"

class Student(models.Model):
    # The auth_user table handles usernames, hashed passwords and permissions.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="student")
    roll_number = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT,
                                   related_name="students")

    class Meta:
        db_table = "students"
        ordering = ["roll_number"]

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username

    def __str__(self):
        return f"{self.roll_number} — {self.full_name}"

class Course(models.Model):
    code = models.CharField(max_length=16, unique=True)
    name = models.CharField(max_length=120)
    department = models.ForeignKey(Department, on_delete=models.PROTECT,
                                   related_name="courses")
    instructor = models.CharField(max_length=100)
    capacity = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1)])
    description = models.TextField(blank=True)

    class Meta:
        db_table = "courses"
        ordering = ["code"]
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gte=1),
                                               name="course_capacity_positive")]

    def __str__(self):
        return f"{self.code} — {self.name}"

class EnrollmentHistory(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="history")
    course_code = models.CharField(max_length=16)
    course_name = models.CharField(max_length=120)
    action = models.CharField(max_length=8, choices=[("enrolled", "Enrolled"), ("dropped", "Dropped")])
    occurred_at = models.DateTimeField()

    class Meta:
        db_table = "enrollment_history"
        ordering = ["-occurred_at", "-id"]


class Enrollment(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="enrollments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "enrollments"
        ordering = ["-enrolled_at"]
        constraints = [models.UniqueConstraint(fields=["student", "course"],
                                                name="one_enrollment_per_student_course")]

    def __str__(self):
        return f"{self.student.roll_number} / {self.course.code}"
