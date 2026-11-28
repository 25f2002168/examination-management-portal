# Examination Management Portal (EMP)

A role-based web application built with Flask and SQLAlchemy for managing academic courses, examinations, assessment rubrics, examiner slots, student bookings, and rubric-based evaluations.

---

## Roles & Key Features

- **Admin**:
  - Dashboard with summary counts across courses, examinations, examiners, students, slots, and bookings.
  - Full CRUD management for **Courses**, **Examinations**, and **Assessment Rubrics**.
  - **Examiner Management**: Approve newly registered examiners and toggle account active status.
  - **Timeline & Phase Controls**: Configure registration/booking windows and toggle slot creation (`is_slot_creation_open`) and student booking (`is_booking_open`) per examination.
  - **Slot & Booking Operations**: Reassign slots to other examiners, reschedule or manage student bookings with capacity checks, and review exam/booking history.
  - **Global Search & Audit Log**: Search across students, examiners, courses, examinations, and bookings, and inspect `AdminActionLog` entries.

- **Examiner**:
  - Account registration and login (requires Admin approval before access).
  - Create and manage examination time slots with capacity limits when slot creation is open.
  - View enrolled students per slot and submit rubric-based marks (`RubricMark`), total marks, and remarks.

- **Student**:
  - Account registration and login.
  - Browse available examinations and book or cancel open examination slots.
  - Track upcoming and completed bookings along with rubric-wise evaluation breakdowns.

---

## Tech Stack & Architecture

- **Backend**: Python, Flask (Application Factory in `app/__init__.py` & Blueprints `auth_bp`, `dashboard_bp`)
- **Database**: SQLite (`instance/examination.db`) with Flask-SQLAlchemy ORM (`User`, `Course`, `Examination`, `ExaminationRubric`, `ExaminerProfile`, `ExaminationSlot`, `Booking`, `RubricMark`, `AdminActionLog`)
- **Authentication & RBAC**: Session-based authentication, Werkzeug password hashing, and `@role_required` decorator
- **Frontend**: Jinja2 HTML templates with Bootstrap 5.3 and Bootstrap Icons

---

## Project Structure

```text
examination-management-portal/
├── app/
│   ├── templates/
│   │   ├── admin/          # Admin management, search, timeline, slots, bookings, history, audit log
│   │   ├── auth/           # Login and student/examiner registration views
│   │   ├── examiner/       # Examiner dashboard, slot creation, student list, evaluation views
│   │   ├── partials/       # Shared navbar, flash messages, and footer
│   │   ├── student/        # Student dashboard, examinations, and slot booking views
│   │   └── index.html      # Landing page with login and registration links
│   ├── __init__.py         # Application factory & SQLAlchemy initialization
│   ├── auth.py             # Landing & authentication routes (/, /login, /logout, /register/*)
│   ├── dashboards.py       # Role-protected routes & dashboards (/admin/*, /examiner/*, /student/*)
│   └── models.py           # SQLAlchemy database models
├── instance/
│   └── examination.db      # SQLite database (auto-created on first run, gitignored)
├── scripts/
│   └── seed_admin.py       # Script to seed the default admin account
├── .gitignore
├── README.md
├── requirements.txt
└── run.py                  # Application entry point
```

---

## Getting Started

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)
Set `SECRET_KEY` in your environment for session security (falls back to a development default in `app/__init__.py` if unset):
```bash
# PowerShell
$env:SECRET_KEY="your-secret-key"

# bash/zsh
export SECRET_KEY="your-secret-key"
```

### 3. Seed Default Admin Account (Optional)
```bash
python scripts/seed_admin.py
```
- **Email**: `admin@iitm.ac.in`
- **Password**: `Admin@123`

### 4. Run the Application
```bash
python run.py
```
*The SQLite database and tables are created automatically on first run.*
