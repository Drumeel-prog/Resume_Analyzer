import re

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user

from app import db
from app.models import User

auth_bp = Blueprint('auth', __name__)

EMAIL_REGEX = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
MIN_PASSWORD_LENGTH = 6


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page and handler"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        errors = _validate_registration(full_name, email, password, confirm_password)

        if errors:
            for error in errors:
                flash(error, 'error')
            # Re-render with the values the user already typed (except passwords)
            return render_template('register.html', full_name=full_name, email=email)

        user = User(full_name=full_name, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login page and handler"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            flash(f'Welcome back, {user.full_name}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('main.dashboard'))

        flash('Invalid email or password.', 'error')
        return render_template('login.html', email=email)

    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Log the current user out and clear their session"""
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('main.index'))


def _validate_registration(full_name, email, password, confirm_password):
    """Validate registration input, returning a list of error messages"""
    errors = []

    if not full_name:
        errors.append('Full name is required.')

    if not email or not EMAIL_REGEX.match(email):
        errors.append('Please enter a valid email address.')
    elif User.query.filter_by(email=email).first():
        errors.append('An account with this email already exists.')

    if len(password) < MIN_PASSWORD_LENGTH:
        errors.append(f'Password must be at least {MIN_PASSWORD_LENGTH} characters long.')

    if password != confirm_password:
        errors.append('Passwords do not match.')

    return errors
