from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Count
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from .models import Department, Student, Course, Enrollment
from .serializers import (DepartmentSerializer, StudentSerializer, CourseSerializer,
                          EnrollmentSerializer, EnrollmentCreateSerializer)
from .services import enroll_student, drop_course

class DepartmentList(generics.ListAPIView):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer

class StudentList(generics.ListAPIView):
    permission_classes = [permissions.IsAdminUser]
    queryset = Student.objects.select_related("user", "department")
    serializer_class = StudentSerializer

class CourseList(generics.ListAPIView):
    queryset = Course.objects.select_related("department").annotate(enrolled_count=Count("enrollments")).order_by("code")
    serializer_class = CourseSerializer

class CourseDetail(generics.RetrieveAPIView):
    queryset = Course.objects.select_related("department").annotate(enrolled_count=Count("enrollments")).order_by("code")
    serializer_class = CourseSerializer

class EnrollmentListCreate(generics.ListCreateAPIView):
    serializer_class = EnrollmentSerializer

    def get_queryset(self):
        records = Enrollment.objects.select_related("student__user", "course")
        if self.request.user.is_staff:
            return records
        return records.filter(student__user=self.request.user)

    def get_serializer_class(self):
        return EnrollmentCreateSerializer if self.request.method == "POST" else EnrollmentSerializer

    def create(self, request, *args, **kwargs):
        student = getattr(request.user, "student", None)
        if request.user.is_staff or not student:
            raise PermissionDenied("Only students can enroll.")
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = enroll_student(student, serializer.validated_data["course"].pk)
        except ValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_409_CONFLICT)
        except IntegrityError:
            return Response({"detail": "Enrollment already exists."}, status=status.HTTP_409_CONFLICT)
        except Course.DoesNotExist:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(EnrollmentSerializer(result).data, status=status.HTTP_201_CREATED)

class EnrollmentDetail(generics.RetrieveDestroyAPIView):
    serializer_class = EnrollmentSerializer

    def get_queryset(self):
        records = Enrollment.objects.select_related("student__user", "course")
        if self.request.user.is_staff:
            return records
        return records.filter(student__user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        if request.user.is_staff:
            raise PermissionDenied("Staff can view records; students drop their own courses.")
        enrollment = self.get_object()
        try:
            drop_course(enrollment.student, enrollment.course_id)
        except (ValidationError, Course.DoesNotExist):
            return Response({"detail": "Enrollment no longer exists."}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)
