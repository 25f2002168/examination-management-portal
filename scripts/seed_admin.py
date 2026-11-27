import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from werkzeug.security import generate_password_hash
from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():
    db.create_all()

    admin = User.query.filter_by(email='admin@iitm.ac.in').first()

    if admin is None:
        admin = User(
            name="System Admin",
            email='admin@iitm.ac.in',
            password_hash=generate_password_hash('Admin@123'),
            role='admin',
            is_active=True,
            is_approved=True
        )

        db.session.add(admin)
        db.session.commit()
        print("Default admin account created.")
    else:
        print("Admin already exists.")
