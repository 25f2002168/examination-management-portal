


from werkzeug.security import generate_password_hash
from app.models import User
from app import create_app, db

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


    else:
        print("Admin alreayd exists")