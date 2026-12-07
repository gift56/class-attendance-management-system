from django.contrib import admin

from .models import Course, Enrollment, Student


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "lecturer", "created_at")
    list_filter = ("lecturer",)
    search_fields = ("code", "title", "lecturer__username")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("matric_number", "first_name", "last_name", "created_at")
    search_fields = ("matric_number", "first_name", "last_name")


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "enrolled_on")
    list_filter = ("course",)
    search_fields = ("student__matric_number", "student__first_name", "course__code")
