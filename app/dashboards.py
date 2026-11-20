from datetime import datetime
from functools import wraps

from flask import Blueprint, session, redirect, url_for, abort, render_template, request
from sqlalchemy import or_

from app import db
from app.models import User, Course, Examination, ExaminationSlot, Booking, ExaminationRubric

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

    examinations = Examination.query.all()

    return render_template('admin_dashboard.html',
        total_courses=total_courses,
        total_examinations=total_examinations,
        total_examiners=total_examiners,
        total_students=total_students,
        total_slots=total_slots,
        total_bookings=total_bookings,
        examinations=examinations)

@dashboard_bp.route('/examiner/dashboard')
@role_required('examiner')
def examiner_dashboard():
    examiner_id = session.get('user_id')

    slots = ExaminationSlot.query.filter_by(examiner_id=examiner_id).order_by(ExaminationSlot.start_time).all()

    return render_template('examiner_dashboard.html',
                           slots=slots)

@dashboard_bp.route('/student/dashboard')
@role_required('student')
def student_dashboard():

    student_id = session.get('user_id')

    bookings = Booking.query.filter_by(
        student_id=student_id
    ).order_by(Booking.id.desc()).all()

    upcoming_bookings = [booking for booking in bookings
        if booking.status == 'booked' and
        booking.slot.start_time > datetime.now()]

    completed_bookings = [booking for booking in bookings
        if booking.marks_obtained is not None]

    return render_template('student_dashboard.html',
        bookings=bookings,
        upcoming_bookings=upcoming_bookings,
        completed_bookings=completed_bookings)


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


@dashboard_bp.route('/admin/examinations', methods=['GET', 'POST'])
@role_required('admin')
def manage_examinations():
    if request.method == 'POST':
        title= request.form.get('title')
        description = request.form.get('description')
        course_id = request.form.get('course_id')

        new_examination = Examination(
            title = title,
            description=description,
            course_id=course_id,
            status='draft'
        )

        db.session.add(new_examination)
        db.session.commit()
        return redirect(url_for('dashboards.manage_examinations'))

    courses = Course.query.all()
    examinations=Examination.query.all()

    return render_template('manage_examinations.html',
                           courses=courses,
                           examinations=examinations)

@dashboard_bp.route('/admin/examinations/edit/<int:examination_id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_examination(examination_id):
    examination =Examination.query.get_or_404(examination_id)

    if request.method == 'POST':
        examination.title = request.form.get('title')
        examination.description = request.form.get('description')
        examination.course_id = request.form.get('course_id')

        db.session.commit()
        return redirect(url_for('dashboards.manage_examinations'))

    courses = Course.query.all()

    return render_template('edit_examination.html',
                           examination=examination,
                           courses=courses)

@dashboard_bp.route('/admin/examinations/delete/<int:examination_id>', methods=['POST'])
@role_required('admin')
def delete_examination(examination_id):
    examination = Examination.query.get_or_404(examination_id)

    if examination.rubrics or examination.slots:
        return 'Cant delete this beacuse rubrics exist'

    db.session.delete(examination)
    db.session.commit()
    return redirect(url_for('dashboards.manage_examinations'))

@dashboard_bp.route('/admin/rubrics', methods=['GET', 'POST'])
@role_required('admin')
def manage_rubrics():

    if request.method == 'POST':

        examination_id =request.form.get('examination_id')
        criterion = request.form.get('criterion')
        description= request.form.get('description')
        max_marks = request.form.get('max_marks')

        new_rubric = ExaminationRubric(
            examination_id=examination_id,
            criterion=criterion,
            description=description,
            max_marks=float(max_marks)
        )

        db.session.add(new_rubric)
        db.session.commit()

        return redirect(url_for('dashboards.manage_rubrics'))

    examinations = Examination.query.all()
    rubrics = ExaminationRubric.query.all()

    return render_template(
        'manage_rubrics.html',
        examinations=examinations,
        rubrics=rubrics)

@dashboard_bp.route('/admin/rubrics/edit/<int:rubric_id>', methods=['GET', 'POST'])
@role_required('admin')
def edit_rubric(rubric_id):
    rubric = ExaminationRubric.query.get_or_404(rubric_id)

    if request.method == 'POST':

        rubric.examination_id = request.form.get('examination_id')
        rubric.criterion = request.form.get('criterion')
        rubric.description = request.form.get('description')
        rubric.max_marks = float(request.form.get('max_marks'))

        db.session.commit()
        return redirect(url_for('dashboards.manage_rubrics'))

    examinations = Examination.query.all()
    return render_template('edit_rubric.html',
                           rubric=rubric,
                           examinations=examinations)


@dashboard_bp.route('/admin/rubrics/delete/<int:rubric_id>', methods=['POST'])
@role_required('admin')
def delete_rubric(rubric_id):
    rubric = ExaminationRubric.query.get_or_404(rubric_id)

    db.session.delete(rubric)
    db.session.commit()

    return redirect(url_for('dashboards.manage_rubrics'))

@dashboard_bp.route('/admin/examiners')
@role_required('admin')
def manage_examiners():

    examiners = User.query.filter_by(role='examiner').all()

    return render_template(
        'manage_examiners.html',
        examiners=examiners
    )


@dashboard_bp.route('/admin/examiners/approve/<int:user_id>', methods=['POST'])
@role_required('admin')
def approve_examiner(user_id):

    examiner = User.query.filter_by(
        id=user_id,
        role='examiner'
    ).first_or_404()

    examiner.is_approved = True
    examiner.is_active = True

    db.session.commit()

    return redirect(url_for('dashboards.manage_examiners'))


@dashboard_bp.route('/admin/examiners/toggle/<int:user_id>', methods=['POST'])
@role_required('admin')
def toggle_examiner(user_id):

    examiner = User.query.filter_by(
        id=user_id,
        role='examiner'
    ).first_or_404()

    examiner.is_active = not examiner.is_active

    db.session.commit()

    return redirect(url_for('dashboards.manage_examiners'))

@dashboard_bp.route('/admin/search')
@role_required('admin')
def admin_search():

    query = request.args.get('q', '').strip()

    students = []
    examiners = []
    examinations = []
    bookings = []

    if query:
        search_term = f"%{query}%"

        students = User.query.filter(
            User.role == 'student',
            (User.name.ilike(search_term) |
             User.email.ilike(search_term) |
             (User.id == int(query) if query.isdigit() else False))
        ).all()

        examiners = User.query.filter(
            User.role == 'examiner',
            (User.name.ilike(search_term) |
             User.email.ilike(search_term) |
             (User.id == int(query) if query.isdigit() else False))
        ).all()

        examinations = Examination.query.filter(
            Examination.title.ilike(search_term) |
            Examination.id.cast(db.String).ilike(search_term)
        ).all()

        bookings = Booking.query.filter(
            Booking.id.cast(db.String).ilike(search_term)
        ).all()

    return render_template(
        'admin_search.html',
        query=query,
        students=students,
        examiners=examiners,
        examinations=examinations,
        bookings=bookings)

@dashboard_bp.route('/admin/examinations/timeline/<int:exam_id>', methods=['GET', 'POST'])
@role_required('admin')
def configure_timeline(exam_id):

    examination = Examination.query.get_or_404(exam_id)

    if request.method== 'POST':
        examination.examiner_registration_start = datetime.fromisoformat(request.form['examiner_start'])
        examination.examiner_registration_end = datetime.fromisoformat(request.form['examiner_end'])
        examination.student_booking_start = datetime.fromisoformat(request.form['booking_start'])
        examination.student_booking_end = datetime.fromisoformat(request.form['booking_end'])

        db.session.commit()

        return redirect(url_for('dashboards.admin_dashboard'))

    return render_template(
        'admin_timeline.html',
        examination=examination)

@dashboard_bp.route('/admin/examinations/toggle/<int:exam_id>/<control>', methods=['POST'])
@role_required('admin')
def toggle_exam_control(exam_id, control):

    examination = Examination.query.get_or_404(exam_id)

    if control == 'slots':
        examination.is_slot_creation_open = not examination.is_slot_creation_open

    elif control == 'booking':
        examination.is_booking_open = not examination.is_booking_open

    else:
        return "invalid control",400

    db.session.commit()

    return redirect(url_for('dashboards.admin_dashboard'))

@dashboard_bp.route('/admin/slots')
@role_required('admin')
def admin_slots():

    slots = ExaminationSlot.query.order_by(
        ExaminationSlot.start_time).all()

    examiners = User.query.filter_by(
        role='examiner',
        is_approved=True,
        is_active=True).all()

    return render_template('admin_slots.html',
        slots=slots,
        examiners=examiners)

@dashboard_bp.route('/admin/bookings', methods=['GET', 'POST'])
@role_required('admin')
def admin_bookings():

    if request.method == 'POST':

        booking_id = request.form.get('booking_id')
        new_slot_id = request.form.get('new_slot_id')

        booking = Booking.query.get_or_404(booking_id)
        new_slot = ExaminationSlot.query.get_or_404(new_slot_id)

        if not new_slot.is_active:
            return "The selected slot is inactive"

        if booking.status != 'booked':
            return "Only active bookings can be rescheduled"

        if new_slot.id == booking.slot_id:
            return redirect(url_for('dashboards.admin_bookings'))

        if new_slot.examination_id != booking.slot.examination_id:
            return "Cannot move booking to a different examination"

        current_bookings = Booking.query.filter_by(
            slot_id=new_slot.id,
            status='booked').count()

        if current_bookings >= new_slot.capacity:
            return "Selected slot is full"

        booking.slot_id = new_slot.id
        db.session.commit()

        return redirect(url_for('dashboards.admin_bookings'))

    bookings = Booking.query.all()
    slots = ExaminationSlot.query.all()

    return render_template('admin_bookings.html',
        bookings=bookings,
        slots=slots)

@dashboard_bp.route('/admin/slots/reassign/<int:slot_id>', methods=['POST'])
@role_required('admin')
def reassign_examiner(slot_id):

    slot = ExaminationSlot.query.get_or_404(slot_id)

    examiner_id = request.form.get('examiner_id')

    examiner = User.query.filter_by(
        id=examiner_id,
        role='examiner',
        is_approved=True,
        is_active=True).first()

    if not examiner:
        return "Invalid or inactive examiner"

    slot.examiner_id = examiner.id
    db.session.commit()

    return redirect(url_for('dashboards.admin_slots'))

@dashboard_bp.route('/admin/history')
@role_required('admin')
def admin_history():

    examinations = Examination.query.all()
    bookings = Booking.query.all()

    return render_template('admin_history.html',
        examinations=examinations,
        bookings=bookings)

@dashboard_bp.route('/examiner/create-slot', methods=['GET', 'POST'])
@role_required('examiner')
def create_slot():

    examiner_id = session.get('user_id')

    examinations = Examination.query.all()

    if request.method == 'POST':

        examination_id = request.form.get('examination_id')
        start_time = datetime.fromisoformat(request.form.get('start_time'))
        end_time = datetime.fromisoformat(request.form.get('end_time'))
        capacity = int(request.form.get('capacity'))

        examination = Examination.query.get_or_404(examination_id)

        now = datetime.now()

        if not examination.is_slot_creation_open:
            return "Slot creation is closed by Admin"

        if examination.examiner_registration_start and now < examination.examiner_registration_start:
            return "Slot creation period has not started"

        if examination.examiner_registration_end and now > examination.examiner_registration_end:
            return "Slot creation period has ended"

        if start_time >= end_time:
            return "End time must be after start time"

        if start_time <= now:
            return "Slots must be created for a future time"

        if capacity <= 0:
            return "Capacity must be greater than zero"

        overlapping_slot = ExaminationSlot.query.filter(
            ExaminationSlot.examiner_id == examiner_id,
            ExaminationSlot.start_time < end_time,
            ExaminationSlot.end_time > start_time,
            ExaminationSlot.is_active == True
        ).first()

        if overlapping_slot:
            return "You already have another slot during this time"

        new_slot = ExaminationSlot(
            examination_id=examination.id,
            examiner_id=examiner_id,
            start_time=start_time,
            end_time=end_time,
            capacity=capacity,
            is_active=True
        )

        db.session.add(new_slot)
        db.session.commit()

        return redirect(url_for('dashboards.examiner_dashboard'))

    return render_template('create_slot.html',
        examinations=examinations)

@dashboard_bp.route('/examiner/slot/<int:slot_id>')
@role_required('examiner')
def view_slot_students(slot_id):

    examiner_id = session.get('user_id')

    slot = ExaminationSlot.query.filter_by(
        id=slot_id,
        examiner_id=examiner_id
    ).first_or_404()

    bookings = Booking.query.filter_by(
        slot_id=slot.id,
        status='booked'
    ).all()

    return render_template('slot_students.html',
        slot=slot,
        bookings=bookings)

@dashboard_bp.route('/student/examinations')
@role_required('student')
def student_examinations():

    search = request.args.get('q', '').strip()

    query = Examination.query.join(Course)

    if search:
        query = query.filter(
            or_(
                Examination.title.ilike(f"%{search}%"),
                Course.course_name.ilike(f"%{search}%"),
                Course.course_code.ilike(f"%{search}%")
            )
        )

    examinations = query.order_by(Examination.id.desc()).all()

    return render_template('student_examinations.html',
        examinations=examinations,
        search=search)

@dashboard_bp.route('/student/examination/<int:exam_id>')
@role_required('student')
def student_exam_slots(exam_id):

    examination = Examination.query.get_or_404(exam_id)

    slots = ExaminationSlot.query.filter_by(
        examination_id=exam_id,
        is_active=True
    ).filter(
        ExaminationSlot.start_time > datetime.now()
    ).order_by(
        ExaminationSlot.start_time
    ).all()

    return render_template('student_exam_slots.html',
        examination=examination,
        slots=slots)

@dashboard_bp.route('/student/book/<int:slot_id>', methods=['POST'])
@role_required('student')
def book_slot(slot_id):

    student_id = session.get('user_id')
    slot = ExaminationSlot.query.get_or_404(slot_id)
    examination = slot.examination

    now = datetime.now()

    # Admin controls
    if not examination.is_booking_open:
        return "Booking is currently closed by admin"

    if examination.student_booking_start and now < examination.student_booking_start:
        return "Booking has not started"

    if examination.student_booking_end and now > examination.student_booking_end:
        return "Booking deadline has passed"

    # Slot validation
    if not slot.is_active:
        return "This slot is unavailable"

    if slot.start_time <= now:
        return "You cannot book a past slot"

    # Capacity check
    booked_count = Booking.query.filter_by(
        slot_id=slot.id,
        status='booked'
    ).count()

    if booked_count >= slot.capacity:
        return "This slot is full"

    # Prevent duplicate examination bookings
    existing_exam_booking = Booking.query.join(
        ExaminationSlot
    ).filter(
        Booking.student_id == student_id,
        Booking.status == 'booked',
        ExaminationSlot.examination_id == examination.id
    ).first()

    if existing_exam_booking:
        return "You already have a booking for this examination"

    # Prevent overlapping bookings
    overlapping_booking = Booking.query.join(
        ExaminationSlot
    ).filter(
        Booking.student_id == student_id,
        Booking.status == 'booked',
        ExaminationSlot.start_time < slot.end_time,
        ExaminationSlot.end_time > slot.start_time
    ).first()

    if overlapping_booking:
        return "You already have another examination during this time."

    booking = Booking(
        student_id=student_id,
        slot_id=slot.id,
        status='booked'
    )

    db.session.add(booking)
    db.session.commit()

    return redirect(url_for('dashboards.student_dashboard'))

@dashboard_bp.route('/student/cancel/<int:booking_id>', methods=['POST'])
@role_required('student')
def cancel_booking(booking_id):

    student_id = session.get('user_id')

    booking = Booking.query.filter_by(
        id=booking_id,
        student_id=student_id
    ).first_or_404()

    if booking.status != 'booked':
        return "This booking is already cancelled or completed"

    if booking.slot.start_time <= datetime.now():
        return "You cannot cancel a booking after its examination has started"

    booking.status = 'cancelled'

    db.session.commit()

    return redirect(url_for('dashboards.student_dashboard'))