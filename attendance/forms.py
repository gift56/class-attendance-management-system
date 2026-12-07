from django import forms
from django.forms import modelformset_factory
from django.utils import timezone

from .models import Attendance, ClassSession, Course, Enrollment, Student


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["code", "title"]
        widgets = {
            "code": forms.TextInput(attrs={"autocomplete": "off"}),
            "title": forms.TextInput(attrs={"autocomplete": "off"}),
        }


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["first_name", "last_name", "matric_number"]
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "matric_number": forms.TextInput(attrs={"autocomplete": "off"}),
        }


class EnrollmentForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = ["student"]

    def __init__(self, *args, course, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = Student.objects.exclude(
            enrollments__course=course
        ).distinct()
        self.fields["student"].empty_label = "Choose a student"


class ClassSessionForm(forms.ModelForm):
    class Meta:
        model = ClassSession
        fields = ["date"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_date(self):
        session_date = self.cleaned_data["date"]
        if session_date > timezone.localdate():
            raise forms.ValidationError(
                "Only class sessions that have already taken place can be recorded."
            )
        return session_date


AttendanceFormSet = modelformset_factory(
    Attendance,
    fields=["status"],
    extra=0,
)
