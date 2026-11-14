import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-key-examination-portal-2026")
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///examination.db"


    db.init_app(app)

    with app.app_context():
        from app import models
        db.create_all()

    from app.auth import auth_bp
    from app.dashboards import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)

    return app