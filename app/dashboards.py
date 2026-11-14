from functools import wraps

from flask import Blueprint, session, redirect, url_for, abort, render_template

from app.models import User

dashboard_bp = Blueprint('dashboards', __name__)

def role_required(required_role):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user_id = session.get('user_id')

            if not user_id:
                return redirect(url_for('auth.login'))

            user = User.query.get(user_id)

            if not user or not user.is_active:
                session.clear()
                return redirect(url_for('auth.login'))

            if user.role == 'examiner' and not user.is_approved:
                session.clear()
                return redirect(url_for('auth.login'))

            if user.role != required_role:
                abort(403)

            return func(*args, **kwargs)

        return wrapper
    return decorator


@dashboard_bp.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    return render_template('admin_dashboard.html')

@dashboard_bp.route('/examiner/dashboard')
@role_required('examiner')
def examiner_dashboard():
    return render_template('examiner_dashboard.html')

@dashboard_bp.route('/student/dashboard')
@role_required('student')
def student_dashboard():
    return render_template('student_dashboard.html')
