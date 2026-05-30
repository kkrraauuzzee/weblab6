from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from .models import db, Course, Category, User, Review
from .tools import CoursesFilter, ImageSaver

bp = Blueprint('courses', __name__, url_prefix='/courses')

COURSE_PARAMS = [
    'author_id', 'name', 'category_id', 'short_desc', 'full_desc'
]

RATING_CHOICES = [
    (5, 'отлично'),
    (4, 'хорошо'),
    (3, 'удовлетворительно'),
    (2, 'неудовлетворительно'),
    (1, 'плохо'),
    (0, 'ужасно'),
]

SORT_OPTIONS = {
    'new': Review.created_at.desc(),
    'positive': Review.rating.desc(),
    'negative': Review.rating.asc(),
}


def params():
    return {p: request.form.get(p) or None for p in COURSE_PARAMS}


def search_params():
    return {
        'name': request.args.get('name'),
        'category_ids': [x for x in request.args.getlist('category_ids') if x],
    }


def get_user_review(course_id):
    if not current_user.is_authenticated:
        return None
    return db.session.execute(
        db.select(Review).filter_by(course_id=course_id, user_id=current_user.id)
    ).scalar()


def create_review_from_form(course):
    rating = request.form.get('rating', type=int)
    text = (request.form.get('text') or '').strip()

    if rating not in range(0, 6):
        flash('Выберите корректную оценку от 0 до 5.', 'danger')
        return False

    if not text:
        flash('Текст отзыва не может быть пустым.', 'danger')
        return False

    if get_user_review(course.id):
        flash('Вы уже оставили отзыв к этому курсу.', 'warning')
        return False

    review = Review(
        rating=rating,
        text=text,
        course_id=course.id,
        user_id=current_user.id,
    )
    course.rating_sum = (course.rating_sum or 0) + rating
    course.rating_num = (course.rating_num or 0) + 1

    db.session.add(review)
    db.session.commit()
    flash('Ваш отзыв успешно добавлен.', 'success')
    return True


@bp.route('/')
def index():
    courses = CoursesFilter(**search_params()).perform()
    pagination = db.paginate(courses)
    courses = pagination.items
    categories = db.session.execute(db.select(Category)).scalars()
    return render_template('courses/index.html',
                           courses=courses,
                           categories=categories,
                           pagination=pagination,
                           search_params=search_params())


@bp.route('/new')
@login_required
def new():
    course = Course()
    categories = db.session.execute(db.select(Category)).scalars()
    users = db.session.execute(db.select(User)).scalars()
    return render_template('courses/new.html',
                           categories=categories,
                           users=users,
                           course=course)


@bp.route('/create', methods=['POST'])
@login_required
def create():
    f = request.files.get('background_img')
    img = None
    course = Course()
    try:
        if f and f.filename:
            img = ImageSaver(f).save()

        image_id = img.id if img else None
        course = Course(**params(), background_image_id=image_id)
        db.session.add(course)
        db.session.commit()
    except IntegrityError as err:
        flash(f'Возникла ошибка при записи данных в БД. Проверьте корректность введённых данных. ({err})', 'danger')
        db.session.rollback()
        categories = db.session.execute(db.select(Category)).scalars()
        users = db.session.execute(db.select(User)).scalars()
        return render_template('courses/new.html',
                               categories=categories,
                               users=users,
                               course=course)

    flash(f'Курс {course.name} был успешно добавлен!', 'success')
    return redirect(url_for('courses.index'))


@bp.route('/<int:course_id>')
def show(course_id):
    course = db.get_or_404(Course, course_id)
    latest_reviews = db.session.execute(
        db.select(Review)
        .filter_by(course_id=course.id)
        .order_by(Review.created_at.desc())
        .limit(5)
    ).scalars()
    user_review = get_user_review(course.id)
    return render_template('courses/show.html',
                           course=course,
                           latest_reviews=latest_reviews,
                           user_review=user_review,
                           rating_choices=RATING_CHOICES)


@bp.route('/<int:course_id>/reviews')
def reviews(course_id):
    course = db.get_or_404(Course, course_id)
    sort = request.args.get('sort', 'new')
    if sort not in SORT_OPTIONS:
        sort = 'new'

    query = db.select(Review).filter_by(course_id=course.id).order_by(SORT_OPTIONS[sort], Review.created_at.desc())
    pagination = db.paginate(query)
    user_review = get_user_review(course.id)

    return render_template('courses/reviews.html',
                           course=course,
                           reviews=pagination.items,
                           pagination=pagination,
                           sort=sort,
                           user_review=user_review,
                           rating_choices=RATING_CHOICES)


@bp.route('/<int:course_id>/reviews/create', methods=['POST'])
@login_required
def create_review(course_id):
    course = db.get_or_404(Course, course_id)
    try:
        create_review_from_form(course)
    except IntegrityError:
        db.session.rollback()
        flash('Возникла ошибка при сохранении отзыва. Возможно, вы уже оставляли отзыв к этому курсу.', 'danger')
    return redirect(request.referrer or url_for('courses.show', course_id=course.id))
