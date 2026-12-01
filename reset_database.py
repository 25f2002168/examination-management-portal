
import os
import shutil

from app import create_app, db
from app.models import (
    User,
    Course,
    Examination,
    ExaminationRubric,
    ExaminerProfile,
    ExaminationSlot,
    Booking,
)

app = create_app()

with app.app_context():

    # 1. Locate the actual SQLite database
    database_path = db.engine.url.database

    if not database_path or not os.path.exists(database_path):
        raise FileNotFoundError(
            f"Database not found: {database_path}"
        )

    # 2. Create a backup
    backup_path = os.path.join(
        os.path.dirname(database_path),
        "examination_backup.db"
    )

    shutil.copy2(database_path, backup_path)

    print(f"Backup created: {backup_path}")

    # 3. Delete dependent records first
    # Optional tables are checked before deletion.
    deletion_order = [
        "admin_action_logs",
        "rubric_marks",
        "bookings",
        "examination_slots",
        "examination_rubrics",
        "examinations",
        "courses",
        "examiner_profiles",
    ]

    for table_name in deletion_order:
        table = db.metadata.tables.get(table_name)

        if table is not None:
            db.session.execute(table.delete())
            print(f"Cleared: {table_name}")

    # 4. Delete students and examiners.
    # Preserve all Admin accounts.
    db.session.execute(
        User.__table__.delete().where(
            User.role != "admin"
        )
    )

    db.session.commit()

    print("\nDatabase reset completed.")
    print("Admin accounts have been preserved.")
    print("All sample records have been cleared.")
    print("Your database tables are still intact.")
