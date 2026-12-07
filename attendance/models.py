from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import (
    Case,
    Count,
    ExpressionWrapper,
    F,
    FloatField,
    Q,
    When,
)
from django.urls import reverse
from django.utils import timezone


class Course(models.Model):
    lecturer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="courses",
    )
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]

    def clean(self):
        super().clean()
        self.code = self.code.strip().upper()
        self.title = self.title.strip()

    def __str__(self):
        return f"{self.code} - {self.title}"

    def get_absolute_url(self):
        return reverse("attendance:course_detail", args=[self.pk])


class Student(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    matric_number = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["last_name", "first_name", "matric_number"]

    def clean(self):
        super().clean()
        self.first_name = self.first_name.strip()
        self.last_name = self.last_name.strip()
        self.matric_number = self.matric_number.strip().upper()

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return f"{self.full_name} ({self.matric_number})"


class EnrollmentQuerySet(models.QuerySet):
    def with_attendance_report(self):
        return (
            self.annotate(
                classes_held=Count(
                    "course__sessions",
                    filter=Q(course__sessions__date__gte=F("enrolled_on")),
                    distinct=True,
                ),
                classes_attended=Count(
                    "student__attendance_records",
                    filter=Q(
                        student__attendance_records__session__course_id=F("course_id"),
                        student__attendance_records__session__date__gte=F(
                            "enrolled_on"
                        ),
                        student__attendance_records__status="present",
                    ),
                    distinct=True,
                ),
                classes_missed=Count(
                    "student__attendance_records",
                    filter=Q(
                        student__attendance_records__session__course_id=F("course_id"),
                        student__attendance_records__session__date__gte=F(
                            "enrolled_on"
                        ),
                        student__attendance_records__status="absent",
                    ),
                    distinct=True,
                ),
            )
            .annotate(
                classes_pending=F("classes_held")
                - F("classes_attended")
                - F("classes_missed")
            )
            .annotate(
                attendance_percentage=Case(
                    When(
                        classes_held__gt=0,
                        classes_pending=0,
                        then=ExpressionWrapper(
                            100.0 * F("classes_attended") / F("classes_held"),
                            output_field=FloatField(),
                        ),
                    ),
                    default=None,
                    output_field=FloatField(),
                )
            )
        )


class Enrollment(models.Model):
    objects = EnrollmentQuerySet.as_manager()

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    enrolled_on = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ["student__last_name", "student__first_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["course", "student"],
                name="unique_student_enrollment_per_course",
            )
        ]

    def __str__(self):
        return f"{self.student} in {self.course}"


class ClassSessionManager(models.Manager):
    @transaction.atomic
    def create_for_course(self, *, course, date):
        session = self.create(course=course, date=date)
        student_ids = Enrollment.objects.filter(course=course).values_list(
            "student_id", flat=True
        )
        Attendance.objects.bulk_create(
            [
                Attendance(session=session, student_id=student_id)
                for student_id in student_ids
            ]
        )
        return session


class ClassSession(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    objects = ClassSessionManager()

    class Meta:
        ordering = ["-date", "-created_at"]
        indexes = [models.Index(fields=["course", "date"])]

    def __str__(self):
        return f"{self.course} on {self.date:%Y-%m-%d}"

    def get_absolute_url(self):
        return reverse("attendance:attendance_mark", args=[self.pk])


class Attendance(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"

    session = models.ForeignKey(
        ClassSession,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    marked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["student__last_name", "student__first_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "student"],
                name="unique_student_attendance_per_session",
            )
        ]

    def clean(self):
        if self.session_id and self.student_id:
            is_enrolled = Enrollment.objects.filter(
                course_id=self.session.course_id,
                student_id=self.student_id,
            ).exists()
            if not is_enrolled:
                raise ValidationError(
                    {"student": "The student is not enrolled in this course."}
                )

    def save(self, *args, **kwargs):
        if self.status == self.Status.PENDING:
            self.marked_at = None
        elif self.marked_at is None:
            self.marked_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.session}: {self.get_status_display()}"
