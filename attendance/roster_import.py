from io import BytesIO
from pathlib import Path
import re
from zipfile import BadZipFile

import pdfplumber
from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from django.core.exceptions import ValidationError
from django.db import transaction
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfminer.pdfparser import PDFSyntaxError

from .models import Enrollment, Student


MAX_ROSTER_UPLOAD_SIZE = 10 * 1024 * 1024
MAX_ROSTER_ROWS = 1000

HEADER_ALIASES = {
    "first_name": {"firstname", "first", "givenname", "forename"},
    "last_name": {"lastname", "last", "surname", "familyname"},
    "matric_number": {
        "matric",
        "matricno",
        "matricnumber",
        "matriculationno",
        "matriculationnumber",
        "registrationnumber",
        "regno",
        "studentnumber",
    },
}


def extract_roster_rows(uploaded_file):
    extension = Path(uploaded_file.name).suffix.casefold()
    if extension not in {".docx", ".pdf"}:
        raise ValidationError("Upload a .docx or .pdf roster.")
    if uploaded_file.size > MAX_ROSTER_UPLOAD_SIZE:
        raise ValidationError("The roster file must be 10 MB or smaller.")

    content = uploaded_file.read(MAX_ROSTER_UPLOAD_SIZE + 1)
    if len(content) > MAX_ROSTER_UPLOAD_SIZE:
        raise ValidationError("The roster file must be 10 MB or smaller.")

    try:
        if extension == ".docx":
            tables = _extract_docx_tables(content)
        else:
            tables = _extract_pdf_tables(content)
    except (BadZipFile, PackageNotFoundError, OSError, PDFSyntaxError, PDFPasswordIncorrect) as exc:
        raise ValidationError(
            "The file could not be read. Check that it is a valid, unprotected DOCX or PDF."
        ) from exc

    rows = _parse_tables(tables)
    if not rows:
        raise ValidationError(
            "No student rows were found. Use a table with matriculation number, "
            "first name, and last name column headers."
        )
    if len(rows) > MAX_ROSTER_ROWS:
        raise ValidationError(
            f"The roster contains more than {MAX_ROSTER_ROWS} student rows."
        )
    return rows


def _extract_docx_tables(content):
    document = Document(BytesIO(content))
    return [
        [[cell.text for cell in row.cells] for row in table.rows]
        for table in document.tables
    ]


def _extract_pdf_tables(content):
    with pdfplumber.open(BytesIO(content)) as document:
        return [
            table
            for page in document.pages
            for table in page.extract_tables()
            if table
        ]


def _normalize_header(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").casefold())


def _header_columns(row):
    normalized = [_normalize_header(cell) for cell in row]
    columns = {}
    for field, aliases in HEADER_ALIASES.items():
        matches = [index for index, value in enumerate(normalized) if value in aliases]
        if len(matches) != 1:
            return None
        columns[field] = matches[0]
    return columns


def _parse_tables(tables):
    rows = []
    columns = None
    for table in tables:
        for raw_row in table:
            values = list(raw_row or [])
            detected_columns = _header_columns(values)
            if detected_columns:
                columns = detected_columns
                continue
            if columns is None:
                continue

            row = {
                field: str(values[index] or "").strip()
                if index < len(values)
                else ""
                for field, index in columns.items()
            }
            if any(row.values()):
                rows.append(row)
    if not rows:
        raise ValidationError(
            "The document needs a header row for matriculation number, first name, and last name."
        )
    return rows


def build_preview_rows(rows, course=None):
    matric_numbers = {
        row["matric_number"].strip().upper()
        for row in rows
        if row["matric_number"].strip()
    }
    students = Student.objects.in_bulk(matric_numbers, field_name="matric_number")
    enrolled_numbers = (
        set(
            Enrollment.objects.filter(course=course).values_list(
                "student__matric_number", flat=True
            )
        )
        if course
        else set()
    )
    seen_numbers = set()
    preview_rows = []

    for row in rows:
        matric_number = row["matric_number"].strip().upper()
        student = students.get(matric_number)
        duplicate_in_file = bool(matric_number and matric_number in seen_numbers)
        if matric_number:
            seen_numbers.add(matric_number)

        if not matric_number or not row["first_name"].strip() or not row["last_name"].strip():
            state = "incomplete"
            message = "Complete the required fields before importing."
            include = True
        elif duplicate_in_file:
            state = "duplicate"
            message = "Duplicate in this file; excluded unless corrected."
            include = False
        elif student and matric_number in enrolled_numbers:
            state = "enrolled"
            message = "Already enrolled in this course; excluded."
            include = False
        elif student and not _names_match(student, row):
            state = "conflict"
            message = "This matric number belongs to a student with a different name."
            include = True
        elif student:
            state = "existing"
            message = "Existing student will be reused."
            include = True
        else:
            state = "new"
            message = "Ready to add."
            include = True

        preview_rows.append(
            {
                **row,
                "include": include,
                "state": state,
                "message": message,
            }
        )
    return preview_rows


def validate_roster_formset(formset):
    if not formset.is_valid():
        return False

    included_forms = [
        form for form in formset.forms if form.cleaned_data.get("include")
    ]
    if not included_forms:
        return True

    matric_numbers = {
        form.cleaned_data["matric_number"] for form in included_forms
    }
    students = Student.objects.in_bulk(matric_numbers, field_name="matric_number")
    seen_numbers = set()

    for form in included_forms:
        data = form.cleaned_data
        matric_number = data["matric_number"]
        if matric_number in seen_numbers:
            form.add_error(
                "matric_number",
                "This matriculation number appears more than once in the selected rows.",
            )
            continue
        seen_numbers.add(matric_number)

        student = students.get(matric_number)
        if student and not _names_match(student, data):
            form.add_error(
                "matric_number",
                "This matric number belongs to a student with a different name. "
                "Correct the row or exclude it.",
            )

    return not any(form.errors for form in formset.forms)


@transaction.atomic
def enroll_roster_formset(formset, course):
    created_students = 0
    created_enrollments = 0
    already_enrolled = 0

    for form in formset.forms:
        data = form.cleaned_data
        if not data.get("include"):
            continue

        student, student_created = _get_or_create_student(data)
        created_students += int(student_created)

        _, enrollment_created = Enrollment.objects.get_or_create(
            course=course,
            student=student,
        )
        if enrollment_created:
            created_enrollments += 1
        else:
            already_enrolled += 1

    return {
        "created_students": created_students,
        "created_enrollments": created_enrollments,
        "already_enrolled": already_enrolled,
    }


@transaction.atomic
def register_roster_formset(formset):
    created_students = 0
    already_registered = 0

    for form in formset.forms:
        data = form.cleaned_data
        if not data.get("include"):
            continue

        _, student_created = _get_or_create_student(data)
        if student_created:
            created_students += 1
        else:
            already_registered += 1

    return {
        "created_students": created_students,
        "already_registered": already_registered,
    }


def _get_or_create_student(data):
    return Student.objects.get_or_create(
        matric_number=data["matric_number"],
        defaults={
            "first_name": data["first_name"],
            "last_name": data["last_name"],
        },
    )


def _names_match(student, row):
    return (
        _normalize_name(student.first_name) == _normalize_name(row["first_name"])
        and _normalize_name(student.last_name) == _normalize_name(row["last_name"])
    )


def _normalize_name(value):
    return " ".join(value.casefold().split())
