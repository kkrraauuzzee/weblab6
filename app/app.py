import os
import shutil
import sys
from flask import Flask, render_template, send_from_directory
from flask_migrate import Migrate
from sqlalchemy.exc import SQLAlchemyError
from .models import db, Category, Image, User, Course
from .auth import bp as auth_bp, init_login_manager
from .courses import bp as courses_bp

app = Flask(__name__)
application = app

app.config.from_pyfile('config.py')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)
migrate = Migrate(app, db)

init_login_manager(app)


@app.errorhandler(SQLAlchemyError)
def handle_sqlalchemy_error(err):
    error_msg = ('Возникла ошибка при подключении к базе данных. '
                 'Повторите попытку позже.')
    return f'{error_msg} (Подробнее: {err})', 500


app.register_blueprint(auth_bp)
app.register_blueprint(courses_bp)


def seed_database():
    """Заполняет локальную SQLite-БД тестовыми данными для быстрой проверки ЛР6."""
    db.create_all()

    if not db.session.execute(db.select(Category)).first():
        db.session.add_all([
            Category(name='Программирование'),
            Category(name='Математика'),
            Category(name='Языкознание'),
        ])
        db.session.commit()

    user = db.session.execute(db.select(User).filter_by(login='user')).scalar()
    if user is None:
        user = User(first_name='Иван', last_name='Иванов', login='user')
        user.set_password('qwerty')
        db.session.add(user)
        db.session.commit()

    demo_user = db.session.execute(db.select(User).filter_by(login='student')).scalar()
    if demo_user is None:
        demo_user = User(first_name='Александр', last_name='Студент', login='student')
        demo_user.set_password('Student123')
        db.session.add(demo_user)
        db.session.commit()

    default_image = db.session.get(Image, 'default-course')
    if default_image is None:
        src = os.path.join(app.static_folder, 'images', 'polytech_logo.png')
        dst = os.path.join(app.config['UPLOAD_FOLDER'], 'default-course.png')
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy(src, dst)
        default_image = Image(
            id='default-course',
            file_name='default-course.png',
            mime_type='image/png',
            md5_hash='default-course-image',
        )
        db.session.add(default_image)
        db.session.commit()

    if not db.session.execute(db.select(Course)).first():
        demo_courses = {
            'Программирование': {
                'name': 'Основы веб-разработки на Flask',
                'short_desc': 'Практический курс по созданию веб-приложений на Flask.',
                'full_desc': 'На курсе рассматриваются маршруты, шаблоны, работа с базой данных, авторизация пользователей и добавление отзывов к онлайн-курсам.',
            },
            'Математика': {
                'name': 'Прикладная математика для анализа данных',
                'short_desc': 'Базовый курс по математическим методам, которые используются при анализе данных.',
                'full_desc': 'Курс знакомит с основами функций, вероятности, статистики и практическими примерами применения математических методов в учебных проектах.',
            },
            'Языкознание': {
                'name': 'Введение в языкознание',
                'short_desc': 'Обзорный курс о языке, его структуре и основных разделах лингвистики.',
                'full_desc': 'На курсе рассматриваются фонетика, морфология, синтаксис, семантика и базовые методы анализа языковых явлений.',
            },
        }

        for category_name, course_data in demo_courses.items():
            category = db.session.execute(db.select(Category).filter_by(name=category_name)).scalar()
            if category is None:
                continue
            db.session.add(Course(
                name=course_data['name'],
                short_desc=course_data['short_desc'],
                full_desc=course_data['full_desc'],
                category_id=category.id,
                author_id=user.id,
                background_image_id=default_image.id,
            ))
        db.session.commit()


@app.route('/')
def index():
    categories = db.session.execute(db.select(Category)).scalars()
    return render_template('index.html', categories=categories)


@app.route('/images/<image_id>')
def image(image_id):
    img = db.get_or_404(Image, image_id)
    return send_from_directory(app.config['UPLOAD_FOLDER'], img.storage_filename)


if 'db' not in sys.argv:
    with app.app_context():
        seed_database()


if __name__ == '__main__':
    app.run(debug=True)
