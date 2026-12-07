from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import (
    AttendanceFormSet,
    ClassSessionForm,
    CourseForm,
    EnrollmentForm,
    StudentForm,
)
from .models import ClassSession, Course, Enrollment


@login_required
def dashboard(request):
    courses = Course.objects.filter(lecturer=request.user)
    return render(request, "attendance/dashboard.html", {"courses": courses})


@login_required
@require_http_methods(["GET", "POST"])
def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        course = form.save(commit=False)
        course.lecturer = request.user
        course.save()
        messages.success(request, "Course created.")
        return redirect(course)
    return render(
        request,
        "attendance/course_form.html",
        {"form": form, "page_title": "Create a course"},
    )


@login_required
def course_detail(request, pk):
    course = get_object_or_404(Course, pk=pk, lecturer=request.user)
    enrollments = course.enrollments.select_related("student")
    sessions = course.sessions.all()
    return render(
        request,
        "attendance/course_detail.html",
        {
            "course": course,
            "enrollments": enrollments,
            "sessions": sessions,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def student_create(request):
    form = StudentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        student = form.save()
        messages.success(request, f"{student.full_name} registered.")
        return redirect("attendance:dashboard")
    return render(
        request,
        "attendance/student_form.html",
        {"form": form, "page_title": "Register a student"},
    )


@login_required
@require_http_methods(["GET", "POST"])
def enrollment_create(request, pk):
    course = get_object_or_404(Course, pk=pk, lecturer=request.user)
    form = EnrollmentForm(request.POST or None, course=course)
    if request.method == "POST" and form.is_valid():
        enrollment = form.save(commit=False)
        enrollment.course = course
        enrollment.save()
        messages.success(
            request, f"{enrollment.student.full_name} enrolled in {course.code}."
        )
        return redirect(course)
    return render(
        request,
        "attendance/enrollment_form.html",
        {
            "form": form,
            "course": course,
            "page_title": "Enroll a student",
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def session_create(request, pk):
    course = get_object_or_404(Course, pk=pk, lecturer=request.user)
    form = ClassSessionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if not course.enrollments.exists():
            form.add_error(
                None,
                "Enroll at least one student before creating a class session.",
            )
        else:
            session = ClassSession.objects.create_for_course(
                course=course,
                date=form.cleaned_data["date"],
            )
            messages.success(
                request,
                "Class session created. Review and mark each student's attendance.",
            )
            return redirect(session)
    return render(
        request,
        "attendance/session_form.html",
        {"form": form, "course": course, "page_title": "Record a class session"},
    )


@login_required
@require_http_methods(["GET", "POST"])
def attendance_mark(request, pk):
    session = get_object_or_404(
        ClassSession.objects.select_related("course"),
        pk=pk,
        course__lecturer=request.user,
    )
    queryset = session.attendance_records.select_related("student")
    formset = AttendanceFormSet(
        request.POST or None,
        queryset=queryset,
    )
    if request.method == "POST" and formset.is_valid():
        with transaction.atomic():
            formset.save()
        messages.success(request, "Attendance saved.")
        return redirect("attendance:course_report", pk=session.course_id)
    return render(
        request,
        "attendance/attendance_mark.html",
        {
            "session": session,
            "formset": formset,
            "has_attendance": queryset.exists(),
        },
    )


@login_required
def course_report(request, pk):
    course = get_object_or_404(Course, pk=pk, lecturer=request.user)
    enrollments = (
        Enrollment.objects.filter(course=course)
        .select_related("student")
        .with_attendance_report()
    )
    report_rows = list(enrollments)
    return render(
        request,
        "attendance/course_report.html",
        {
            "course": course,
            "report_rows": report_rows,
            "sessions_held": course.sessions.count(),
            "is_complete": all(
                enrollment.classes_pending == 0 for enrollment in report_rows
            ),
        },
    )


def page_not_found(request, exception):
    return render(request, "attendance/404.html", status=404)
