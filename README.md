# Class Attendance Management System

A Django application for lecturers to manage courses, student enrollments, class sessions, and attendance reports.

## Set up locally

```powershell
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Sign in at `/accounts/login/`. The superuser can manage users in Django admin; create a lecturer account there if needed. Any authenticated user assigned as a course lecturer can manage that course.

Development generates a temporary secret key automatically. For deployment, set `DJANGO_SECRET_KEY` to a securely generated value, set `DJANGO_DEBUG=False`, and configure `DJANGO_ALLOWED_HOSTS` as a comma-separated list of allowed host names.

To preview the production-style 404 page locally in PowerShell:

```powershell
$env:DJANGO_DEBUG = "false"
$env:DJANGO_SECRET_KEY = (uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
$env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1"
uv run python manage.py runserver --insecure
```

## Lecturer workflow

1. Create a course from the dashboard.
2. Register students individually or import a roster from the **Register a student** page to add students globally. To add and enroll a whole class at once, use **Import roster** from that course's enrollment page. Both import flows accept DOCX or text-based PDF tables headed by matriculation number, first name, and last name; review and edit extracted rows before saving. Scanned PDFs and files larger than 10 MB are not supported.
3. Enroll registered students in the relevant course.
4. After a lecture takes place, record its date and mark students present or absent individually, in bulk by selection, or all at once.
5. View the course report for classes held, attended, missed, pending, and attendance percentage.

Attendance starts as pending. Reports show a percentage after the student's attendance entries are resolved. Student-level class totals include sessions held on or after that student's enrollment date.

## Run tests

```powershell
uv run python manage.py test
```