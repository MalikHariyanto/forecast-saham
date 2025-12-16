# Database configuration for TES Forecast App
# Copy this file to config.py and update with your settings

class Config:
    # MySQL Database Configuration (Laragon default)
    DB_HOST = 'localhost'
    DB_USER = 'root'
    DB_PASSWORD = ''  # Laragon default is empty password
    DB_NAME = 'tes_forecast'
    DB_PORT = 3306
    
    # Flask Configuration
    SECRET_KEY = 'your-secret-key-change-this-in-production'
    
    # SQLAlchemy Configuration (alternative)
    SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
