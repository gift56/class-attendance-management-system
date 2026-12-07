from io import BytesIO
from unittest.mock import Mock, patch
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from docx import Document

from .models import Attendance, ClassSession, Course, Enrollment, Student
from .roster_import import extract_roster_rows


def build_docx_roster(rows):
    document = Document()
    table = document.add_table(rows=1, cols=3)
    for cell, heading in zip(
        table.rows[0].cells,
        ("Matriculation Number", "Last Name", "First Name"),
    ):
        cell.text = heading
    for matric_number, last_name, first_name in rows:
        cells = table.add_row().cells
        cells[0].text = matric_number
        cells[1].text = last_name
        cells[2].text = first_name
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


class AttendanceWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.lecturer = user_model.objects.create_user(
            username="lecturer",
            password="test-password",
        )
        self.other_lecturer = user_model.objects.create_user(
            username="other",
            password="test-password",
        )
        self.course = Course.objects.create(
            lecturer=self.lecturer,
            code="CSC101",
            title="Introduction to Computing",
        )
        self.first_student = Student.objects.create(
            first_name="Ada",
            last_name="Lovelace",
            matric_number="MAT001",
        )
        self.second_student = Student.objects.create(
            first_name="Grace",
            last_name="Hopper",
            matric_number="MAT002",
        )
        self.first_enrollment = Enrollment.objects.create(
            course=self.course,
            student=self.first_student,
            enrolled_on=date(2026, 1, 1),
        )
        self.second_enrollment = Enrollment.objects.create(
            course=self.course,
            student=self.second_student,
            enrolled_on=date(2026, 1, 1),
        )

    def test_dashboard_displays_project_author_details(self):
        self.client.force_login(self.lecturer)

        response = self.client.get(reverse("attendance:dashboard"))

        self.assertContains(response, "EFE ASIEGHWU GIFT")
        self.assertContains(response, "CMP2412084")
        self.assertContains(response, "COMPUTER SCIENCE")
        self.assertContains(response, "D1014681")
        self.assertContains(
            response,
            "DCOS304 (Web and Mobile Application development)",
        )

    def test_session_creation_creates_pending_records_for_enrolled_students(self):
        session = ClassSession.objects.create_for_course(
            course=self.course,
            date=date(2026, 1, 5),
        )

        records = list(session.attendance_records.order_by("student_id"))
        self.assertEqual(len(records), 2)
        self.assertTrue(
            all(record.status == Attendance.Status.PENDING for record in records)
        )

    def test_report_counts_attended_missed_and_pending_and_hides_incomplete_rate(self):
        first_session = ClassSession.objects.create_for_course(
            course=self.course,
            date=date(2026, 1, 5),
        )
        second_session = ClassSession.objects.create_for_course(
            course=self.course,
            date=date(2026, 1, 12),
        )
        first_session.attendance_records.filter(student=self.first_student).update(
            status=Attendance.Status.PRESENT
        )
        first_session.attendance_records.filter(student=self.second_student).update(
            status=Attendance.Status.ABSENT
        )
        second_session.attendance_records.filter(student=self.first_student).update(
            status=Attendance.Status.PRESENT
        )

        report_rows = {
            enrollment.student_id: enrollment
            for enrollment in Enrollment.objects.filter(course=self.course)
            .with_attendance_report()
        }

        first_report = report_rows[self.first_student.pk]
        self.assertEqual(first_report.classes_held, 2)
        self.assertEqual(first_report.classes_attended, 2)
        self.assertEqual(first_report.classes_missed, 0)
        self.assertEqual(first_report.classes_pending, 0)
        self.assertEqual(first_report.attendance_percentage, 100)

        second_report = report_rows[self.second_student.pk]
        self.assertEqual(second_report.classes_held, 2)
        self.assertEqual(second_report.classes_attended, 0)
        self.assertEqual(second_report.classes_missed, 1)
        self.assertEqual(second_report.classes_pending, 1)
        self.assertIsNone(second_report.attendance_percentage)

    def test_student_report_excludes_sessions_before_enrollment_date(self):
        earlier_session = ClassSession.objects.create_for_course(
            course=self.course,
            date=date(2026, 1, 3),
        )
        earlier_session.attendance_records.filter(student=self.first_student).delete()
        self.first_enrollment.enrolled_on = date(2026, 1, 5)
        self.first_enrollment.save(update_fields=["enrolled_on"])

        later_session = ClassSession.objects.create_for_course(
            course=self.course,
            date=date(2026, 1, 8),
        )
        later_session.attendance_records.filter(student=self.first_student).update(
            status=Attendance.Status.PRESENT
        )

        enrollment = Enrollment.objects.filter(pk=self.first_enrollment.pk).with_attendance_report().get()
        self.assertEqual(enrollment.classes_held, 1)
        self.assertEqual(enrollment.classes_attended, 1)
        self.assertEqual(enrollment.classes_pending, 0)
        self.assertEqual(enrollment.attendance_percentage, 100)

    def test_course_data_is_scoped_to_signed_in_lecturer(self):
        self.client.force_login(self.lecturer)
        response = self.client.get(
            reverse("attendance:course_detail", args=[self.course.pk])
        )
        self.assertEqual(response.status_code, 200)

        self.client.force_login(self.other_lecturer)
        response = self.client.get(
            reverse("attendance:course_detail", args=[self.course.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_course_creation_assigns_current_lecturer(self):
        self.client.force_login(self.lecturer)
        response = self.client.post(
            reverse("attendance:course_create"),
            {"code": "eng201", "title": "Engineering Design"},
        )

        self.assertEqual(response.status_code, 302)
        course = Course.objects.get(code="ENG201")
        self.assertEqual(course.lecturer, self.lecturer)

    def test_student_registration_normalizes_matric_number_and_rejects_duplicates(self):
        self.client.force_login(self.lecturer)
        url = reverse("attendance:student_create")
        student_data = {
            "first_name": "Katherine",
            "last_name": "Johnson",
            "matric_number": "mat003",
        }

        response = self.client.post(url, student_data)

        self.assertEqual(response.status_code, 302)
        student = Student.objects.get(matric_number="MAT003")
        self.assertEqual(student.full_name, "Katherine Johnson")

        response = self.client.post(url, student_data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Student.objects.filter(matric_number="MAT003").count(), 1)

    def test_future_class_session_is_rejected(self):
        self.client.force_login(self.lecturer)
        response = self.client.post(
            reverse("attendance:session_create", args=[self.course.pk]),
            {"date": (timezone.localdate() + timedelta(days=1)).isoformat()},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already taken place")
        self.assertFalse(ClassSession.objects.filter(course=self.course).exists())

    def test_enrollment_and_session_workflow_creates_pending_roster(self):
        student = Student.objects.create(
            first_name="Katherine",
            last_name="Johnson",
            matric_number="MAT003",
        )
        self.client.force_login(self.lecturer)
        enrollment_response = self.client.post(
            reverse("attendance:enrollment_create", args=[self.course.pk]),
            {"student": student.pk},
        )
        self.assertEqual(enrollment_response.status_code, 302)
        self.assertTrue(
            Enrollment.objects.filter(course=self.course, student=student).exists()
        )

        session_response = self.client.post(
            reverse("attendance:session_create", args=[self.course.pk]),
            {"date": timezone.localdate().isoformat()},
        )
        self.assertEqual(session_response.status_code, 302)
        session = ClassSession.objects.get(course=self.course)
        self.assertEqual(session.attendance_records.count(), 3)
        self.assertTrue(
            all(
                record.status == Attendance.Status.PENDING
                for record in session.attendance_records.all()
            )
        )

    def test_marking_attendance_updates_report(self):
        session = ClassSession.objects.create_for_course(
            course=self.course,
            date=date(2026, 1, 5),
        )
        records = list(session.attendance_records.order_by("student_id"))
        self.client.force_login(self.lecturer)

        response = self.client.post(
            reverse("attendance:attendance_mark", args=[session.pk]),
            {
                "form-TOTAL_FORMS": "2",
                "form-INITIAL_FORMS": "2",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-id": str(records[0].pk),
                "form-0-status": Attendance.Status.PRESENT,
                "form-1-id": str(records[1].pk),
                "form-1-status": Attendance.Status.ABSENT,
            },
        )

        self.assertRedirects(
            response,
            reverse("attendance:course_report", args=[self.course.pk]),
        )
        self.assertEqual(
            Attendance.objects.get(pk=records[0].pk).status,
            Attendance.Status.PRESENT,
        )
        self.assertEqual(
            Attendance.objects.get(pk=records[1].pk).status,
            Attendance.Status.ABSENT,
        )
        self.assertIsNotNone(Attendance.objects.get(pk=records[0].pk).marked_at)
        report = self.client.get(
            reverse("attendance:course_report", args=[self.course.pk])
        )
        self.assertContains(report, "100.0%")
        self.assertContains(report, "0.0%")

    def test_attendance_page_offers_bulk_actions_and_real_icons(self):
        session = ClassSession.objects.create_for_course(
            course=self.course,
            date=timezone.localdate(),
        )
        self.client.force_login(self.lecturer)

        response = self.client.get(
            reverse("attendance:attendance_mark", args=[session.pk])
        )

        self.assertContains(response, "Mark selected present")
        self.assertContains(response, "Mark all absent")
        self.assertContains(response, 'href="#icon-arrow-left"')
        self.assertNotContains(response, "←")


class RosterImportTests(TestCase):
    def setUp(self):
        self.lecturer = get_user_model().objects.create_user(
            username="roster-lecturer",
            password="test-password",
        )
        self.course = Course.objects.create(
            lecturer=self.lecturer,
            code="MAT201",
            title="Applied Mathematics",
        )
        self.client.force_login(self.lecturer)
        self.url = reverse("attendance:enrollment_import", args=[self.course.pk])

    def make_upload(self, rows, filename="roster.docx"):
        content_type = (
            "application/pdf"
            if filename.endswith(".pdf")
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        return SimpleUploadedFile(
            filename,
            build_docx_roster(rows),
            content_type=content_type,
        )

    def post_preview(self, rows):
        return self.client.post(
            self.url,
            {
                "phase": "preview",
                "roster_file": self.make_upload(rows),
            },
        )

    def test_student_registration_page_links_to_roster_import(self):
        response = self.client.get(reverse("attendance:student_create"))

        self.assertContains(response, "Import roster")
        self.assertContains(
            response,
            f'href="{reverse("attendance:student_import")}"',
        )

    def build_save_data(self, response, edits=None, excluded_indexes=None):
        formset = response.context["formset"]
        edits = edits or {}
        excluded_indexes = set(excluded_indexes or ())
        data = {
            "phase": "save",
            f"{formset.prefix}-TOTAL_FORMS": str(len(formset.forms)),
            f"{formset.prefix}-INITIAL_FORMS": str(len(formset.forms)),
            f"{formset.prefix}-MIN_NUM_FORMS": "0",
            f"{formset.prefix}-MAX_NUM_FORMS": "1000",
        }
        for index, form in enumerate(formset.forms):
            initial = form.initial
            prefix = f"{formset.prefix}-{index}"
            if index not in excluded_indexes:
                data[f"{prefix}-include"] = "on"
            for field in ("first_name", "last_name", "matric_number"):
                data[f"{prefix}-{field}"] = edits.get(
                    (index, field),
                    initial[field],
                )
        return data

    def test_global_roster_import_registers_students_without_course_enrollment(self):
        existing = Student.objects.create(
            first_name="Ada",
            last_name="Lovelace",
            matric_number="MAT001",
        )
        import_url = reverse("attendance:student_import")
        response = self.client.post(
            import_url,
            {
                "phase": "preview",
                "roster_file": self.make_upload(
                    [
                        ("MAT001", "Lovelace", "Ada"),
                        ("MAT002", "Hopper", "Grace"),
                    ]
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["preview_entries"][0]["state"], "existing")
        self.assertEqual(response.context["preview_entries"][1]["state"], "new")
        self.assertEqual(Student.objects.count(), 1)

        response = self.client.post(import_url, self.build_save_data(response))

        self.assertRedirects(response, reverse("attendance:dashboard"))
        self.assertEqual(Student.objects.count(), 2)
        self.assertTrue(Student.objects.filter(pk=existing.pk).exists())
        self.assertFalse(Enrollment.objects.exists())

    def test_global_roster_import_blocks_existing_student_name_conflicts(self):
        Student.objects.create(
            first_name="Ada",
            last_name="Lovelace",
            matric_number="MAT001",
        )
        import_url = reverse("attendance:student_import")
        response = self.client.post(
            import_url,
            {
                "phase": "preview",
                "roster_file": self.make_upload([("MAT001", "Lovelace", "Wrong")]),
            },
        )

        self.assertEqual(response.context["preview_entries"][0]["state"], "conflict")
        response = self.client.post(import_url, self.build_save_data(response))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "belongs to a student with a different name")
        self.assertEqual(Student.objects.count(), 1)

    def test_docx_preview_is_editable_and_saves_only_after_confirmation(self):
        response = self.post_preview(
            [
                ("MAT100", "Johnson", "Katherine"),
                ("MAT101", "Vaughan", "Dorothy"),
            ]
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Review extracted students")
        self.assertEqual(Student.objects.count(), 0)

        save_data = self.build_save_data(
            response,
            edits={(0, "first_name"): "Katie"},
        )
        response = self.client.post(self.url, save_data)

        self.assertRedirects(response, self.course.get_absolute_url())
        self.assertEqual(Student.objects.get(matric_number="MAT100").first_name, "Katie")
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 2)

    def test_existing_student_is_reused_and_name_conflicts_are_blocked(self):
        existing = Student.objects.create(
            first_name="Ada",
            last_name="Lovelace",
            matric_number="MAT001",
        )
        response = self.post_preview([("MAT001", "Lovelace", "Ada")])
        self.assertEqual(response.context["preview_entries"][0]["state"], "existing")

        response = self.client.post(self.url, self.build_save_data(response))
        self.assertRedirects(response, self.course.get_absolute_url())
        self.assertEqual(Student.objects.filter(matric_number="MAT001").count(), 1)
        self.assertTrue(
            Enrollment.objects.filter(course=self.course, student=existing).exists()
        )

        other_course = Course.objects.create(
            lecturer=self.lecturer,
            code="MAT202",
            title="Linear Algebra",
        )
        other_url = reverse("attendance:enrollment_import", args=[other_course.pk])
        response = self.client.post(
            other_url,
            {
                "phase": "preview",
                "roster_file": self.make_upload([("MAT001", "Lovelace", "Wrong")]),
            },
        )
        self.assertEqual(response.context["preview_entries"][0]["state"], "conflict")

        response = self.client.post(other_url, self.build_save_data(response))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "belongs to a student with a different name")
        self.assertFalse(Enrollment.objects.filter(course=other_course).exists())

    def test_duplicate_rows_are_flagged_and_excluded_from_initial_import(self):
        response = self.post_preview(
            [
                ("MAT100", "Johnson", "Katherine"),
                ("MAT100", "Johnson", "Katherine"),
            ]
        )

        self.assertEqual(response.context["preview_entries"][1]["state"], "duplicate")
        self.assertFalse(response.context["preview_entries"][1]["include"])
        response = self.client.post(
            self.url,
            self.build_save_data(response, excluded_indexes={1}),
        )
        self.assertRedirects(response, self.course.get_absolute_url())
        self.assertEqual(Student.objects.filter(matric_number="MAT100").count(), 1)
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 1)

    @patch("attendance.roster_import.pdfplumber.open")
    def test_pdf_table_uses_named_columns_regardless_of_order(self, open_pdf):
        page = Mock()
        page.extract_tables.return_value = [
            [
                ["Last Name", "Matriculation Number", "First Name"],
                ["Lovelace", "MAT001", "Ada"],
            ]
        ]
        document = Mock()
        document.pages = [page]
        open_pdf.return_value.__enter__.return_value = document
        uploaded_file = SimpleUploadedFile(
            "students.pdf",
            b"%PDF-1.7 test",
            content_type="application/pdf",
        )

        rows = extract_roster_rows(uploaded_file)

        self.assertEqual(
            rows,
            [
                {
                    "first_name": "Ada",
                    "last_name": "Lovelace",
                    "matric_number": "MAT001",
                }
            ],
        )


@override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
class CustomNotFoundTests(TestCase):
    def test_unknown_url_renders_branded_404(self):
        response = self.client.get("/not-a-real-page/")

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "attendance/404.html")
        self.assertContains(response, "We couldn’t find that page", status_code=404)
        self.assertNotContains(response, "Using the URLconf defined in", status_code=404)

    def test_missing_course_renders_branded_404(self):
        lecturer = get_user_model().objects.create_user(
            username="404-lecturer",
            password="test-password",
        )
        self.client.force_login(lecturer)

        response = self.client.get("/courses/999/")

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "attendance/404.html")
