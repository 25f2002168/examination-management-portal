from datetime import datetime
from functools import wraps

from flask import Blueprint, session, redirect, url_for, abort, render_template, request, flash
from sqlalchemy import or_

from app import db
from app.models import User, Course, Examination, ExaminationSlot, Booking, ExaminationRubric, RubricMark, \
    AdminActionLog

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

    return render_template('admin/admin_dashboard.html',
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

    return render_template('examiner/examiner_dashboard.html',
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

    rubric_marks = RubricMark.query.filter(
        RubricMark.booking_id.in_(
            [booking.id for booking in bookings]
        )
    ).all() if bookings else []

    rubric_marks_by_booking = {}

    for mark in rubric_marks:
        rubric_marks_by_booking.setdefault(
            mark.booking_id, []
        ).append(mark)

    return render_template('student/student_dashboard.html',
        bookings=bookings,
        upcoming_bookings=upcoming_bookings,
        completed_bookings=completed_bookings,
        rubric_marks_by_booking=rubric_marks_by_booking)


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

    return render_template('admin/manage_courses.html',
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

    return render_template('admin/edit_course.html',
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
            status='published'
        )

        db.session.add(new_examination)
        db.session.commit()
        return redirect(url_for('dashboards.manage_examinations'))

    courses = Course.query.all()
    examinations=Examination.query.all()

    return render_template('admin/manage_examinations.html',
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

    return render_template('admin/edit_examination.html',
                           examination=examination,
                           courses=courses)

@dashboard_bp.route('/admin/examinations/delete/<int:examination_id>', methods=['POST'])
@role_required('admin')
def delete_examination(examination_id):
    examination = Examination.query.get_or_404(examination_id)

    if examination.rubrics or examination.slots:
        return 'Cant delete this beacuse rubrics or slots exist'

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
        'admin/manage_rubrics.html',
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
    return render_template('admin/edit_rubric.html',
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
        'admin/manage_examiners.html',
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

    search = request.args.get('q', '').strip()

    students = []
    examiners = []
    courses = []
    examinations = []
    bookings = []

    if search:

        # Students
        students = User.query.filter(
            User.role == 'student',
            or_(
                User.name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.id == int(search) if search.isdigit() else False
            )
        ).all()

        # Examiners
        examiners = User.query.filter(
            User.role == 'examiner',
            or_(
                User.name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.id == int(search) if search.isdigit() else False
            )
        ).all()

        # Courses
        courses = Course.query.filter(
            or_(
                Course.course_code.ilike(f'%{search}%'),
                Course.course_name.ilike(f'%{search}%')
            )
        ).all()

        # Examinations
        examinations = Examination.query.filter(
            or_(
                Examination.title.ilike(f'%{search}%'),
                Examination.id == int(search) if search.isdigit() else False
            )
        ).all()

        # Bookings
        bookings = Booking.query.join(
            User, Booking.student_id == User.id
        ).join(
            ExaminationSlot
        ).join(
            Examination
        ).join(
            Course
        ).filter(
            or_(
                User.name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                Examination.title.ilike(f'%{search}%'),
                Course.course_code.ilike(f'%{search}%'),
                Booking.id == int(search) if search.isdigit() else False
            )
        ).all()

    return render_template(
        'admin/admin_search.html',
        search=search,
        students=students,
        examiners=examiners,
        courses=courses,
        examinations=examinations,
        bookings=bookings
    )


def update_status(examination):
    now = datetime.now()

    examination.is_slot_creation_open = examination.examiner_registration_start <= now < examination.examiner_registration_end

    examination.is_booking_open = examination.student_booking_start <= now < examination.student_booking_end
    db.session.commit()
@dashboard_bp.route('/admin/examinations/timeline/<int:exam_id>', methods=['GET', 'POST'])
@role_required('admin')
def configure_timeline(exam_id):

    examination = Examination.query.get_or_404(exam_id)

    if request.method== 'POST':
        examination.examiner_registration_start = datetime.fromisoformat(request.form['examiner_start'])
        examination.examiner_registration_end = datetime.fromisoformat(request.form['examiner_end'])
        examination.student_booking_start = datetime.fromisoformat(request.form['booking_start'])
        examination.student_booking_end = datetime.fromisoformat(request.form['booking_end'])

        if  examination.examiner_registration_start >= examination.examiner_registration_end:
            return "Examiner registration start must be before end"

        if examination.student_booking_start  >= examination.student_booking_end:
            return "Booking start must be before end"

        update_status(examination)

        db.session.commit()

        return redirect(url_for('dashboards.admin_dashboard'))

    return render_template('admin/admin_timeline.html',
        examination=examination)

@dashboard_bp.route('/admin/examinations/toggle/<int:exam_id>/<control>', methods=['POST'])
# not used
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

    return render_template('admin/admin_slots.html',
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

        student_id = booking.student_id
        old_slot = booking.slot

        if booking.status != 'booked':
            return "Only active bookings can be rescheduled"

        if not new_slot.is_active:
            return "The selected slot is inactive"

        if new_slot.start_time <= datetime.now():
            return "Cannot reschedule to a past slot"

        if new_slot.examination_id != old_slot.examination_id:
            return "Cannot move booking to another examination"

        if new_slot.id == old_slot.id:
            return redirect(url_for('dashboards.admin_bookings'))

        current_bookings = Booking.query.filter_by(
            slot_id=new_slot.id,
            status='booked'
        ).count()

        if current_bookings >= new_slot.capacity:
            return "Selected slot is full"

        duplicate = Booking.query.join(
            ExaminationSlot
        ).filter(
            Booking.student_id == student_id,
            Booking.status == 'booked',
            ExaminationSlot.examination_id == new_slot.examination_id,
            Booking.id != booking.id
        ).first()

        if duplicate:
            return "Student already has another booking for this examination"

        conflict = Booking.query.join(
            ExaminationSlot
        ).filter(
            Booking.student_id == student_id,
            Booking.status == 'booked',
            Booking.id != booking.id,
            ExaminationSlot.start_time < new_slot.end_time,
            ExaminationSlot.end_time > new_slot.start_time
        ).first()

        if conflict:
            return "Student has another examination during this time"

        booking.slot_id = new_slot.id

        log = AdminActionLog(
            admin_id=session.get('user_id'),
            action="Booking Rescheduled",
            details=(
                f"Booking #{booking.id} for {booking.student.name} "
                f"moved from Slot #{old_slot.id} to Slot #{new_slot.id}"
            )
        )

        db.session.add(log)

        db.session.commit()

        return redirect(url_for('dashboards.admin_bookings'))

    bookings = Booking.query.order_by(
        Booking.id.desc()
    ).all()

    slots = ExaminationSlot.query.order_by(
        ExaminationSlot.start_time
    ).all()

    return render_template('admin/admin_bookings.html',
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
        is_active=True
    ).first()

    if not examiner:
        return "Invalid, inactive, or unapproved examiner"

    if slot.examiner_id == examiner.id:
        return redirect(url_for('dashboards.admin_slots'))

    conflict = ExaminationSlot.query.filter(
        ExaminationSlot.examiner_id == examiner.id,
        ExaminationSlot.id != slot.id,
        ExaminationSlot.is_active == True,
        ExaminationSlot.start_time < slot.end_time,
        ExaminationSlot.end_time > slot.start_time
    ).first()

    if conflict:
        return "This examiner already has another slot during this time"

    slot.examiner_id = examiner.id

    old_examiner = slot.examiner.name

    log = AdminActionLog(
        admin_id=session.get('user_id'),
        action="Examiner Reassigned",
        details=(
            f"Slot #{slot.id}: examiner changed from "
            f"{old_examiner} to {examiner.name}"
        )
    )

    db.session.add(log)

    db.session.commit()

    return redirect(url_for('dashboards.admin_slots'))

@dashboard_bp.route('/admin/history')
@role_required('admin')
def admin_history():

    status = request.args.get('status', '')
    examination_id = request.args.get('examination_id', '')

    query = Booking.query.join(
        ExaminationSlot
    ).join(Examination)

    if status:
        query = query.filter(Booking.status == status)

    if examination_id:
        query = query.filter(Examination.id == examination_id)

    bookings = query.order_by(
        ExaminationSlot.start_time.desc()
    ).all()

    examinations = Examination.query.order_by(
        Examination.title
    ).all()

    return render_template('admin/admin_history.html',
        bookings=bookings,
        examinations=examinations,
        selected_status=status,
        selected_examination=examination_id)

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

    return render_template('examiner/create_slot.html',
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

    return render_template('examiner/slot_students.html',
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

    return render_template('student/student_examinations.html',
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

    return render_template('student/student_exam_slots.html',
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
        return "You already have another examination during this time"

    booking = Booking(
        student_id=student_id,
        slot_id=slot.id,
        status='booked'
    )

    db.session.add(booking)
    db.session.commit()

    flash("Booking successful!", "success")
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

@dashboard_bp.route('/examiner/evaluate/<int:booking_id>', methods=['GET', 'POST'])
@role_required('examiner')
def evaluate_student(booking_id):

    examiner_id = session.get('user_id')

    # Examiner can only access their own bookings
    booking = Booking.query.join(
        ExaminationSlot
    ).filter(
        Booking.id == booking_id,
        ExaminationSlot.examiner_id == examiner_id
    ).first_or_404()

    examination = booking.slot.examination

    rubrics = ExaminationRubric.query.filter_by(
        examination_id=examination.id
    ).all()

    if not rubrics:
        return "No rubrics configured for this examination."

    if booking.status != 'booked':
        return "This booking is not eligible for evaluation."

    if booking.slot.start_time > datetime.now():
        return "You cannot evaluate a student before the examination."

    if request.method == 'POST':

        total_marks = 0
        submitted_marks = []

        # Validate every criterion
        for rubric in rubrics:

            field_name = f'rubric_{rubric.id}'

            try:
                marks = float(request.form.get(field_name, ''))
            except (ValueError, TypeError):
                return f"Invalid marks entered for {rubric.criterion}"

            if marks < 0 or marks > rubric.max_marks:
                return (
                    f"Marks for {rubric.criterion} "
                    f"must be between 0 and {rubric.max_marks}"
                )

            total_marks += marks

            submitted_marks.append((rubric, marks))

        remarks = request.form.get('remarks', '').strip()

        # Save/update individual rubric marks
        for rubric, marks in submitted_marks:

            rubric_mark = RubricMark.query.filter_by(
                booking_id=booking.id,
                rubric_id=rubric.id
            ).first()

            if rubric_mark:
                rubric_mark.marks = marks
            else:
                rubric_mark = RubricMark(
                    booking_id=booking.id,
                    rubric_id=rubric.id,
                    marks=marks
                )
                db.session.add(rubric_mark)

        booking.marks_obtained = total_marks
        booking.remarks = remarks

        db.session.commit()

        return redirect(url_for('dashboards.view_slot_students',slot_id=booking.slot_id))

    # Load previously saved marks
    existing_marks = {
        mark.rubric_id: mark.marks
        for mark in RubricMark.query.filter_by(
            booking_id=booking.id
        ).all()
    }

    return render_template('examiner/examiner_evaluate.html',
        booking=booking,
        rubrics=rubrics,
        existing_marks=existing_marks)

@dashboard_bp.route('/admin/audit-log')
@role_required('admin')
def admin_audit_log():

    logs = AdminActionLog.query.order_by(
        AdminActionLog.timestamp.desc()
    ).all()

    return render_template('admin/admin_audit_log.html',
        logs=logs)