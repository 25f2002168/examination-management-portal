from functools import wraps

from flask import Blueprint, session, redirect, url_for, abort, render_template, request

from app import db
from app.models import User, Course, Examination, ExaminationSlot, Booking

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
    total_courses = Course.query.count()
    total_examinations = Examination.query.count()
    total_examiners = User.query.filter_by(role='examiner').count()
    total_students = User.query.filter_by(role='student').count()
    total_slots = ExaminationSlot.query.count()
    total_bookings = Booking.query.count()


    return render_template('admin_dashboard.html',
                           total_courses=total_courses,
                           total_examinations=total_examinations,
                           total_examiners=total_examiners,
                           total_students=total_students,
                           total_slots=total_slots,
                           total_bookings=total_bookings)

@dashboard_bp.route('/examiner/dashboard')
@role_required('examiner')
def examiner_dashboard():
    return render_template('examiner_dashboard.html')

@dashboard_bp.route('/student/dashboard')
@role_required('student')
def student_dashboard():
    return render_template('student_dashboard.html')

@dashboard_bp.route('/admin/courses', methods=['GET', 'POST'])
@role_required('admin')
def manage_courses():

    if request.method == 'POST':
        course_code = request.form.get('course_code')
        course_name = request.form.get('course_name')
        description = request.form.get('description')

        existing_course = Course.query.filter_by(course_code=course_code).first()

        if existing_course:
            return 'Course code already exists'

        new_course = Course(
            course_code=course_code,
            course_name=course_name,
            description=description
        )

        db.session.add(new_course)
        db.session.commit()
        return redirect(url_for('dashboards.manage_courses'))

    courses= Course.query.all()

    return render_template('manage_courses.html',
                           courses=courses)

@dashboard_bp.route('/admin/courses/edit/<int:course_id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)

    if request.method == 'POST':
        course_code = request.form.get('course_code')
        course_name = request.form.get('course_name')
        description = request.form.get('description')

        existing_course = Course.query.filter(
            Course.course_code == course_code,
            Course.id != course_id
        ).first()

        if existing_course:
            return "Course code already exist"

        course.course_code= course_code
        course.course_name = course_name
        course.description=description

        db.session.commit()
        return redirect(url_for('dashboards.manage_courses'))

    return render_template('edit_course.html',
                           course=course)

@dashboard_bp.route('/admin/courses/delete/<int:course_id>', methods=['POST'])
@role_required('admin')
def delete_course(course_id):
    course= Course.query.get_or_404(course_id)

    if course.examinations:
        return 'Cant delete this because examinations exist'

    db.session.delete(course)
    db.session.commit()

    return redirect(url_for('dashboards.manage_courses'))

