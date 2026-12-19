"""Shared enrollment business logic, called from both the UI and REST API."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Course, Enrollment, EnrollmentHistory


def record_event(student, course, action, occurred_at):
    EnrollmentHistory.objects.create(
        student=student, course_code=course.code, course_name=course.name,
        action=action, occurred_at=occurred_at,
    )

@transaction.atomic
def enroll_student(student, course_id):
    # Lock the matching course row until the transaction ends.
    # Two simultaneous requests for the same course cannot overbook it.
    course = Course.objects.select_for_update().get(pk=course_id)
    if Enrollment.objects.filter(student=student, course=course).exists():
        raise ValidationError("You are already enrolled in this course.")
    if Enrollment.objects.filter(course=course).count() >= course.capacity:
        raise ValidationError("This course is full.")
    enrollment = Enrollment.objects.create(student=student, course=course)
    record_event(student, course, "enrolled", enrollment.enrolled_at)
    return enrollment

@transaction.atomic
def drop_course(student, course_id):
    course = Course.objects.select_for_update().get(pk=course_id)
    deleted, _ = Enrollment.objects.filter(student=student, course_id=course_id).delete()
    if not deleted:
        raise ValidationError("You are not enrolled in this course.")
    record_event(student, course, "dropped", timezone.now())
