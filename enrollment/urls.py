from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("enrollments/history/", views.history, name="history"),
    path("enrollments/", views.enrollment_list, name="enrollment_list"),
    path("courses/<int:course_id>/enroll/", views.enroll, name="enroll"),
    path("courses/<int:course_id>/drop/", views.drop, name="drop"),
    path("api/", include("enrollment.api_urls")),
]
