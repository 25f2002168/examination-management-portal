# Examination Management Portal (EMP)

A role-based web application built with Flask and SQLAlchemy for managing academic examinations, slots, evaluations, and student bookings.

---

## Roles & Key Features

- **Admin**:
  - Dashboard with summary analytics.
  - Full CRUD operations for Courses, Examinations, and Assessment Rubrics.
  - Examiner approvals and account status toggles.
  - Examination timelines and phase controls (slot creation & student booking).
  - Slot reassignment, booking rescheduling with capacity checks, and global search.
  - Audit history of exams and bookings.

- **Examiner**:
  - Registration and profile creation (requires Admin approval).
  - Slot creation and management.
  - Student evaluation against examination rubrics.

- **Student**:
  - Account registration and login.
  - Examination discovery and slot booking.
  - Schedule tracking and evaluation results viewing.

---

## Tech Stack & Architecture

- **Backend**: Python, Flask (Application Factory & Blueprints)
- **Database**: SQLite with Flask-SQLAlchemy (Relational ORM)
- **Authentication**: Session-based auth, Werkzeug password hashing, `@role_required` RBAC decorator
- **Frontend**: Jinja2 HTML templates

---

## Project Structure

```text
examination-management-portal/
├── app/
│   ├── templates/          # Jinja2 HTML views (auth, admin, dashboards)
│   ├── __init__.py         # App factory & DB initialization
│   ├── auth.py             # Registration, login, logout routes
│   ├── dashboards.py       # RBAC decorator & admin/user dashboard routes
│   ├── models.py           # Database models (User, Course, Exam, Slot, Booking, Rubric)
│   └── seed_admin.py       # Script to seed default admin account
├── instance/
│   └── examination.db      # SQLite database
├── run.py                  # Application entry point
├── README.md
└── .gitignore
```

---

## Getting Started

### 1. Run the Application
```bash
python run.py
```
*The database and tables are created automatically on first run.*

### 2. Seed Default Admin Account (Optional)
```bash
python app/seed_admin.py
```
- **Email**: `admin@iitm.ac.in`
- **Password**: `Admin@123`
