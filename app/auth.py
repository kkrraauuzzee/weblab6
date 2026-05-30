from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from .models import db, User

bp = Blueprint('auth', __name__, url_prefix='/auth')


def init_login_manager(app):
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Для доступа к данной странице необходимо пройти процедуру аутентификации.'
    login_manager.login_message_category = 'warning'
    login_manager.user_loader(load_user)
    login_manager.init_app(app)


def load_user(user_id):
    return db.session.get(User, int(user_id))


@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        login_value = request.form.get('login')
        password = request.form.get('password')
        remember = request.form.get('remember') == 'on'
        if login_value and password:
            user = db.session.execute(db.select(User).filter_by(login=login_value)).scalar()
            if user and user.check_password(password):
                login_user(user, remember=remember)
                flash('Вы успешно аутентифицированы.', 'success')
                next_page = request.args.get('next')
                return redirect(next_page or url_for('index'))
        flash('Введены неверные логин и/или пароль.', 'danger')
    return render_template('auth/login.html')


@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = request.form
    if request.method == 'POST':
        login_value = (form.get('login') or '').strip()
        password = form.get('password') or ''
        password_repeat = form.get('password_repeat') or ''
        first_name = (form.get('first_name') or '').strip()
        last_name = (form.get('last_name') or '').strip()
        middle_name = (form.get('middle_name') or '').strip() or None

        errors = []
        if not login_value:
            errors.append('Логин не может быть пустым.')
        if not first_name:
            errors.append('Имя не может быть пустым.')
        if not last_name:
            errors.append('Фамилия не может быть пустой.')
        if len(password) < 6:
            errors.append('Пароль должен содержать не менее 6 символов.')
        if password != password_repeat:
            errors.append('Пароли не совпадают.')
        if db.session.execute(db.select(User).filter_by(login=login_value)).scalar():
            errors.append('Пользователь с таким логином уже существует.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register.html', form=form)

        try:
            user = User(first_name=first_name, last_name=last_name, middle_name=middle_name, login=login_value)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash('Регистрация выполнена успешно.', 'success')
            return redirect(url_for('courses.index'))
        except IntegrityError:
            db.session.rollback()
            flash('Не удалось зарегистрировать пользователя. Проверьте введённые данные.', 'danger')

    return render_template('auth/register.html', form=form)


@bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))
