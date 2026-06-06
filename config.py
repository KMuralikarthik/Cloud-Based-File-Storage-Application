import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key-change-me'
    # Use SQLite for easy local development if MySQL is not configured yet
    # MySQL format: 'mysql+mysqlconnector://user:password@localhost/dbname'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///storage.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Storage Configuration (Local Mock vs AWS S3)
    STORAGE_TYPE = os.environ.get('STORAGE_TYPE') or 'local' # 'local' or 's3'
    LOCAL_STORAGE_PATH = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'local_uploads')
    
    # AWS Configuration
    AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
    AWS_REGION = os.environ.get('AWS_REGION') or 'us-east-1'
    S3_BUCKET_NAME = os.environ.get('S3_BUCKET_NAME')
