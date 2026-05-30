import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SECRET_KEY = 'secret-key'

# Для локальной проверки используется SQLite. На хостинге можно заменить URI на MySQL.
SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///' + os.path.join(BASE_DIR, 'project.db'))
SQLALCHEMY_TRACK_MODIFICATIONS = False
SQLALCHEMY_ECHO = False

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'media', 'images')
