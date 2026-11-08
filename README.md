# Examination Management Portal

The **Examination Management Portal** provides role-based management for academic evaluations:
- **Admin**: Oversees platform operations, approves examiner profiles, provisions courses, and monitors examinations.
- **Examiner**: Manages availability slots, conducts evaluations, and records marks against standardized assessment rubrics.
- **Student**: Explores scheduled examinations, books examination slots, and tracks evaluation results.

---

## Current status

The project is structured following the Flask Application Factory pattern, with core relational data modeling and database seeding completed.

### Completed Milestones & Components
- **Flask application setup `app/__init__.py` `README.md` `.gitignore`**
- **Relational Data Models `app/models.py`**
  - **`User`** (`users`):
    - `id` (Integer, Primary Key)
    - `name` (String, Not Null)
    - `email` (String, Unique, Not Null)
    - `password_hash` (String, Not Null)
    - `role` (String, Not Null) - e.g., `'admin'`, `'examiner'`, `'student'`
    - `is_active` (Boolean, Default: `True`)
    - `is_approved` (Boolean, Default: `False`)
  - **`ExaminerProfile`** (`examiner_profiles`):
    - `id` (Integer, Primary Key)
    - `user_id` (Integer, Foreign Key: `users.id`, Unique, Not Null)
    - `qualification` (String)
    - `specialization` (String)
    - `experience` (Integer)
    - `designation` (String)
  - **`Course`** (`courses`):
    - `id` (Integer, Primary Key)
    - `course_code` (String, Unique, Not Null)
    - `course_name` (String, Not Null)
    - `description` (Text)
  - **`Examination`** (`examinations`):
    - `id` (Integer, Primary Key)
    - `title` (String, Not Null)
    - `description` (Text)
    - `course_id` (Integer, Foreign Key: `courses.id`, Not Null)
    - `status` (String, Default: `'draft'`)
  - **`ExaminationRubric`** (`examination_rubrics`):
    - `id` (Integer, Primary Key)
    - `examination_id` (Integer, Foreign Key: `examinations.id`, Not Null)
    - `criterion` (String, Not Null)
    - `description` (Text)
    - `max_marks` (Float, Not Null)
  - **`ExaminationSlot`** (`examination_slots`):
    - `id` (Integer, Primary Key)
    - `examination_id` (Integer, Foreign Key: `examinations.id`, Not Null)
    - `examiner_id` (Integer, Foreign Key: `users.id`, Not Null)
    - `start_time` (DateTime, Not Null)
    - `end_time` (DateTime, Not Null)
    - `capacity` (Integer, Not Null)
    - `is_active` (Boolean, Default: `True`)
  - **`Booking`** (`bookings`):
    - `id` (Integer, Primary Key)
    - `student_id` (Integer, Foreign Key: `users.id`, Not Null)
    - `slot_id` (Integer, Foreign Key: `examination_slots.id`, Not Null)
    - `status` (String, Default: `'booked'`)
    - `marks_obtained` (Float)
    - `remarks` (Text)
- **Database Seeding `app/seed_admin.py`**

