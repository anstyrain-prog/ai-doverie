import os
from urllib.parse import quote_plus

class Config:
    # Секретный ключ для Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # OpenAI API ключ
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    
    # Google Cloud Storage
    GOOGLE_CLOUD_STORAGE_BUCKET = os.environ.get('GOOGLE_CLOUD_STORAGE_BUCKET')
    GOOGLE_APPLICATION_CREDENTIALS = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    
    # Cloud SQL конфигурация
    DB_USER = os.environ.get('DB_USER', 'postgres')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_NAME = os.environ.get('DB_NAME', 'ai_doverie')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')
    
    # Для Cloud SQL Proxy (если используется)
    CLOUD_SQL_CONNECTION_NAME = os.environ.get('CLOUD_SQL_CONNECTION_NAME')
    
    # Формирование DATABASE_URL
    if CLOUD_SQL_CONNECTION_NAME:
        # Для Cloud SQL через Unix socket
        DATABASE_URL = f"postgresql://{DB_USER}:{quote_plus(DB_PASSWORD)}@/{DB_NAME}?host=/cloudsql/{CLOUD_SQL_CONNECTION_NAME}"
    else:
        # Для обычного подключения (локальная разработка или внешний IP)
        DATABASE_URL = f"postgresql://{DB_USER}:{quote_plus(DB_PASSWORD)}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Максимальный размер загружаемого файла (16MB)
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    
    # Разрешенные расширения файлов
    ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'pdf', 'docx', 'doc'}

class DevelopmentConfig(Config):
    DEBUG = True
    # Для локальной разработки можно использовать SQLite
    if not Config.CLOUD_SQL_CONNECTION_NAME:
        SQLALCHEMY_DATABASE_URI = 'sqlite:///src/database/app.db'

class ProductionConfig(Config):
    DEBUG = False
    # В продакшене обязательно используем Cloud SQL
    pass

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}

