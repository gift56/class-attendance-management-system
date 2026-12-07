from django import forms
from django.forms import formset_factory, modelformset_factory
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


class RosterUploadForm(forms.Form):
    roster_file = forms.FileField(
        label="Student list",
        widget=forms.ClearableFileInput(
            attrs={"accept": ".docx,.pdf", "class": "file-input"}
        ),
    )

    def clean_roster_file(self):
        uploaded_file = self.cleaned_data["roster_file"]
        if not uploaded_file.name.casefold().endswith((".docx", ".pdf")):
            raise forms.ValidationError("Upload a .docx or .pdf roster.")
        if uploaded_file.size > 10 * 1024 * 1024:
            raise forms.ValidationError("The roster file must be 10 MB or smaller.")
        return uploaded_file


class RosterRowForm(forms.Form):
    include = forms.BooleanField(
        required=False,
        initial=True,
        label="Import this row",
    )
    first_name = forms.CharField(max_length=100, label="First name", required=False)
    last_name = forms.CharField(max_length=100, label="Last name", required=False)
    matric_number = forms.CharField(
        max_length=50,
        label="Matriculation number",
        required=False,
    )

    def clean_first_name(self):
        return " ".join(self.cleaned_data["first_name"].split())

    def clean_last_name(self):
        return " ".join(self.cleaned_data["last_name"].split())

    def clean_matric_number(self):
        return self.cleaned_data["matric_number"].strip().upper()

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("include"):
            for field in ("first_name", "last_name", "matric_number"):
                if not cleaned_data.get(field):
                    self.add_error(field, "This field is required for included rows.")
        return cleaned_data


RosterRowFormSet = formset_factory(
    RosterRowForm,
    extra=0,
    max_num=1000,
    validate_max=True,
)


AttendanceFormSet = modelformset_factory(
    Attendance,
    fields=["status"],
    extra=0,
)
