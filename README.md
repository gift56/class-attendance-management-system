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

Development generates a temporary secret key automatically. For deployment, set `DJANGO_SECRET_KEY` to a securely generated value and `DJANGO_DEBUG=False`; configure `ALLOWED_HOSTS` for the deployment environment as well.

## Lecturer workflow

1. Create a course from the dashboard.
2. Register each student with their name and matriculation number.
3. Enroll registered students in the relevant course.
4. After a lecture takes place, record its date and mark each student's attendance as present or absent.
5. View the course report for classes held, attended, missed, pending, and attendance percentage.

Attendance starts as pending. Reports show a percentage after the student's attendance entries are resolved. Student-level class totals include sessions held on or after that student's enrollment date.

## Run tests

```powershell
uv run python manage.py test
```