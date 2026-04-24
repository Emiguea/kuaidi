from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from celery import Celery
from config import config

db = SQLAlchemy()
migrate = Migrate()
celery = Celery(__name__)

class ContextTask(celery.Task):
    def __call__(self, *args, **kwargs):
        from app import create_app
        app = create_app('default')
        with app.app_context():
            return self.run(*args, **kwargs)

def create_app(config_name):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app) if hasattr(config[config_name], 'init_app') else None
    
    db.init_app(app)
    migrate.init_app(app, db)
    
    celery.conf.update(
        broker_url=app.config.get('CELERY_BROKER_URL'),
        result_backend=app.config.get('CELERY_RESULT_BACKEND'),
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='Asia/Shanghai',
        enable_utc=True
    )
    celery.Task = ContextTask
    
    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.api import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api')
    
    return app
