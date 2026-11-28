
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from app.models import User
from werkzeug.security import generate_password_hash, check_password_hash

from app import db

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    return render_template('index.html')


@auth_bp.route('/register/student', methods=['GET', 'POST'])
def student_register():
    if request.method=='POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        existing_user= User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered')
            return redirect(url_for('auth.student_register'))

        new_user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role='student',
            is_active=True,
            is_approved=True
        )

        db.session.add(new_user)
        db.session.commit()

        flash('Registration succcessful, Please log in')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_student.html')

@auth_bp.route('/register/examiner', methods=['GET', 'POST'])
def examiner_register():
    if request.method=='POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        existing_user= User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered')
            return redirect(url_for('auth.examiner_register'))

        new_user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role='examiner',
            is_active=True,
            is_approved=False
        )

        db.session.add(new_user)
        db.session.commit()

        flash('Registration succcessful, Wait for admin approval')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_examiner.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method=='POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):

            if not user.is_active:
                flash('Your account is inactive')
                return redirect(url_for('auth.login'))

            if user.role=='examiner' and not user.is_approved:
                flash('Your account is awaiting admin approval')
                return redirect(url_for('auth.login'))

            session.clear()
            session['user_id']= user.id
            session['role'] = user.role

            if user.role=='admin':
                return redirect(url_for('dashboards.admin_dashboard'))

            elif user.role== 'examiner':
                return redirect(url_for('dashboards.examiner_dashboard'))

            elif user.role == 'student':
                return redirect(url_for('dashboards.student_dashboard'))

        flash('Invalid email or password')

    return render_template('auth/login.html')

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out")

    return redirect(url_for("auth.login"))