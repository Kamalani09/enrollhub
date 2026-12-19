from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Count, F, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from django.core.exceptions import PermissionDenied
from .forms import RegistrationForm, ProfileForm
from .models import Department, Student, Course, Enrollment
from .services import enroll_student, drop_course


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            user = form.save()
        except IntegrityError:
            form.add_error(None, "The username or roll number was just registered. Try another.")
        else:
            login(request, user)
            messages.success(request, "Your student account has been created.")
            return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


def student_for(user):
    return getattr(user, "student", None)


@login_required
def profile(request):
    student = student_for(request.user)
    if not student or request.user.is_staff:
        raise PermissionDenied
    form = ProfileForm(request.POST if request.method == "POST" else None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.instance.save(update_fields=form.Meta.fields)
        messages.success(request, "Your profile has been updated.")
        return redirect("profile")
    return render(request, "enrollment/profile.html", {"student": student, "form": form})


@login_required
def history(request):
    student = student_for(request.user)
    if not student or request.user.is_staff:
        raise PermissionDenied
    return render(request, "enrollment/history.html", {"events": student.history.all()})


@login_required
def dashboard(request):
    student = student_for(request.user)
    courses = Course.objects.select_related("department").annotate(enrolled_count=Count("enrollments")).order_by("code")
    query = request.GET.get("q", "").strip()
    department = request.GET.get("department", "")
    if query:
        courses = courses.filter(Q(name__icontains=query) | Q(code__icontains=query) |
                                 Q(instructor__icontains=query))
    if department.isdigit():
        courses = courses.filter(department_id=int(department))

    enrolled_ids = set()
    if student:
        enrolled_ids = set(student.enrollments.values_list("course_id", flat=True))
    open_only = request.GET.get("open") == "1"
    if open_only:
        courses = courses.filter(enrolled_count__lt=F("capacity"))
    course_rows = list(courses)
    for course in course_rows:
        course.seats_left = max(0, course.capacity - course.enrolled_count)
        course.is_enrolled = course.pk in enrolled_ids

    is_staff = request.user.is_staff
    available = Course.objects.exclude(pk__in=enrolled_ids).annotate(
        total=Count("enrollments")
    ).filter(capacity__gt=F("total"))
    return render(request, "enrollment/dashboard.html", {
        "courses": course_rows, "departments": Department.objects.all(),
        "query": query, "selected_department": department, "student": student,
        "open_only": open_only,
        "stats": [
            ("Total courses", Course.objects.count()),
            ("Departments", Department.objects.count()),
            ("Students" if is_staff else "My courses", Student.objects.count() if is_staff else len(enrolled_ids)),
            ("Enrollments" if is_staff else "Available to join", Enrollment.objects.count() if is_staff else available.count()),
        ],
    })


@login_required
def enrollment_list(request):
    records = Enrollment.objects.select_related("student__user", "student__department",
                                                "course__department")
    student = student_for(request.user)
    if not request.user.is_staff:
        records = records.filter(student=student) if student else records.none()
    query = request.GET.get("q", "").strip()
    if query:
        records = records.filter(Q(course__code__icontains=query) | Q(course__name__icontains=query) |
                                 Q(student__roll_number__icontains=query) |
                                 Q(student__user__first_name__icontains=query))
    return render(request, "enrollment/enrollments.html", {"records": records, "query": query,
                                                            "student": student})


@login_required
@require_POST
def enroll(request, course_id):
    student = student_for(request.user)
    if not student or request.user.is_staff:
        messages.error(request, "Only student accounts can enroll.")
        return redirect("dashboard")
    get_object_or_404(Course, pk=course_id)
    try:
        enroll_student(student, course_id)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    except IntegrityError:
        messages.error(request, "The enrollment already exists.")
    except Course.DoesNotExist:
        messages.error(request, "This course is no longer available.")
    else:
        messages.success(request, "Successfully enrolled!")
    return redirect("dashboard")


@login_required
@require_POST
def drop(request, course_id):
    student = student_for(request.user)
    if not student or request.user.is_staff:
        messages.error(request, "Only student accounts can drop a course.")
        return redirect("enrollment_list")
    try:
        drop_course(student, course_id)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    except Course.DoesNotExist:
        messages.error(request, "This course is no longer available.")
    else:
        messages.success(request, "Course dropped. The seat is available again.")
    return redirect("enrollment_list")
