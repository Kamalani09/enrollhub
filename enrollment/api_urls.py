from django.urls import path
from . import api

urlpatterns = [
    path("departments/", api.DepartmentList.as_view(), name="api_departments"),
    path("students/", api.StudentList.as_view(), name="api_students"),
    path("courses/", api.CourseList.as_view(), name="api_courses"),
    path("courses/<int:pk>/", api.CourseDetail.as_view(), name="api_course"),
    path("enrollments/", api.EnrollmentListCreate.as_view(), name="api_enrollments"),
    path("enrollments/<int:pk>/", api.EnrollmentDetail.as_view(), name="api_enrollment"),
]
