from django.urls import path

from . import views

app_name = "attendance"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("courses/new/", views.course_create, name="course_create"),
    path("courses/<int:pk>/", views.course_detail, name="course_detail"),
    path(
        "courses/<int:pk>/enroll/",
        views.enrollment_create,
        name="enrollment_create",
    ),
    path(
        "courses/<int:pk>/sessions/new/",
        views.session_create,
        name="session_create",
    ),
    path("courses/<int:pk>/report/", views.course_report, name="course_report"),
    path("students/new/", views.student_create, name="student_create"),
    path(
        "sessions/<int:pk>/attendance/",
        views.attendance_mark,
        name="attendance_mark",
    ),
]
