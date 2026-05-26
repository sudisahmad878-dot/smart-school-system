import os
import secrets
from datetime import timedelta

class Config:
    # ─── Security ─────────────────────────────────────────────
    # Generate a new random key on every server start so browser
    # sessions are always cleared — user must login each time.
    SECRET_KEY = secrets.token_hex(32)
    
    # ─── Database ─────────────────────────────────────────────
    MYSQL_HOST     = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER     = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'sudaisahmad')
    MYSQL_DB       = os.environ.get('MYSQL_DB', 'school_management_db')
    MYSQL_PORT     = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_CURSORCLASS = 'DictCursor'

    # ─── Session ──────────────────────────────────────────────
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY    = True
    SESSION_COOKIE_SECURE      = False  # Set True in production with HTTPS

    # ─── Upload ───────────────────────────────────────────────
    UPLOAD_FOLDER      = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf', 'docx'}

    # ─── App Info ─────────────────────────────────────────────
    SCHOOL_NAME    = "Al-Noor Academy"
    SCHOOL_TAGLINE = "Nurturing Minds, Building Future"
    SCHOOL_EMAIL   = "info@alnooracademy.edu.pk"
    SCHOOL_PHONE   = "+92-21-XXXXXXX"
    SCHOOL_ADDRESS = "Karachi, Sindh, Pakistan"
    ACADEMIC_YEAR  = "2024-25"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config = {
    'development': DevelopmentConfig,
    'production':  ProductionConfig,
    'default':     DevelopmentConfig
}