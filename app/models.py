from datetime import datetime

from app import db


class User(db.Model):

    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    email = db.Column(db.String, unique=True, nullable=False)
    password_hash = db.Column(db.String, nullable=False)

    role = db.Column(db.String, nullable=False)
    is_active = db.Column(db.Boolean, default=True)


    is_approved = db.Column(db.Boolean, default=False)

    examiner_profile = db.relationship("ExaminerProfile", back_populates="user", uselist=False)

class Course(db.Model):


    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String, unique=True, nullable=False)
    course_name = db.Column(db.String, nullable=False)
    description = db.Column(db.Text)

    examinations = db.relationship("Examination", back_populates='course')

class Examination(db.Model):


    __tablename__ = 'examinations'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False)
    description = db.Column(db.Text)

    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)

    status = db.Column(db.String, default='draft')

    course = db.relationship("Course", back_populates='examinations')

    rubrics = db.relationship("ExaminationRubric", back_populates='examination')

    slots = db.relationship("ExaminationSlot", back_populates='examination')

    examiner_registration_start = db.Column(db.DateTime)
    examiner_registration_end = db.Column(db.DateTime)

    student_booking_start = db.Column(db.DateTime)
    student_booking_end = db.Column(db.DateTime)

    is_slot_creation_open = db.Column(db.Boolean, default=False)
    is_booking_open = db.Column(db.Boolean, default=False)

class ExaminationRubric(db.Model):


    __tablename__ = 'examination_rubrics'

    id= db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'),nullable=False)

    criterion = db.Column(db.String, nullable=False)
    description=db.Column(db.Text)
    max_marks=db.Column(db.Float, nullable=False)

    examination = db.relationship('Examination', back_populates='rubrics')

class ExaminerProfile(db.Model):


    __tablename__ = 'examiner_profiles'

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)

    qualification = db.Column(db.String)
    specialization = db.Column(db.String)
    experience = db.Column(db.Integer)
    designation = db.Column(db.String)

    user = db.relationship('User', back_populates='examiner_profile')

class ExaminationSlot(db.Model):


    __tablename__= 'examination_slots'

    id = db.Column(db.Integer, primary_key=True)

    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)

    examiner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    start_time= db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    examination = db.relationship('Examination', back_populates='slots')

    examiner = db.relationship('User')

    bookings = db.relationship('Booking', back_populates='slot')

class Booking(db.Model):


    __tablename__= 'bookings'

    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    slot_id = db.Column(db.Integer, db.ForeignKey('examination_slots.id'), nullable=False)

    status = db.Column(db.String, default='booked')
    marks_obtained = db.Column(db.Float)
    remarks = db.Column(db.Text)

    student= db.relationship('User')

    slot = db.relationship('ExaminationSlot', back_populates='bookings')

class RubricMark(db.Model):
    __tablename__ = 'rubric_marks'

    id = db.Column(db.Integer, primary_key=True)

    booking_id = db.Column(db.Integer,db.ForeignKey('bookings.id'),nullable=False)

    rubric_id = db.Column(db.Integer,db.ForeignKey('examination_rubrics.id'),nullable=False)

    marks = db.Column(db.Float, nullable=False)

    booking = db.relationship('Booking')
    rubric = db.relationship('ExaminationRubric')

    __table_args__ = (db.UniqueConstraint(
            'booking_id',
            'rubric_id',
            name='unique_booking_rubric'
        ),
    )

class AdminActionLog(db.Model):
    __tablename__ = 'admin_action_logs'

    id = db.Column(db.Integer, primary_key=True)

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False
    )

    action = db.Column(db.String(100), nullable=False)

    details = db.Column(db.Text, nullable=False)

    timestamp = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    admin = db.relationship('User')