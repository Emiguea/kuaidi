import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hard-to-guess-string'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'kuaidi.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL') or 'redis://localhost:6379/0'
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND') or 'redis://localhost:6379/0'
    
    SMS_ADAPTER_TYPE = os.environ.get('SMS_ADAPTER_TYPE') or 'default'
    SMS_GATEWAY_URL = os.environ.get('SMS_GATEWAY_URL') or 'https://api.sms-gateway.com/send'
    SMS_GATEWAY_API_KEY = os.environ.get('SMS_GATEWAY_API_KEY') or 'your-api-key'
    
    ALIYUN_ACCESS_KEY_ID = os.environ.get('ALIYUN_ACCESS_KEY_ID')
    ALIYUN_ACCESS_KEY_SECRET = os.environ.get('ALIYUN_ACCESS_KEY_SECRET')
    ALIYUN_SIGN_NAME = os.environ.get('ALIYUN_SIGN_NAME')
    ALIYUN_TEMPLATE_CODE = os.environ.get('ALIYUN_TEMPLATE_CODE')
    
    TENCENT_SECRET_ID = os.environ.get('TENCENT_SECRET_ID')
    TENCENT_SECRET_KEY = os.environ.get('TENCENT_SECRET_KEY')
    TENCENT_SDK_APP_ID = os.environ.get('TENCENT_SDK_APP_ID')
    TENCENT_SIGN_NAME = os.environ.get('TENCENT_SIGN_NAME')
    
    SUPPORTED_LANGUAGES = ['zh', 'en']
    DEFAULT_LANGUAGE = 'zh'

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

class ProductionConfig(Config):
    pass

config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
