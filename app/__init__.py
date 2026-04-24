import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from celery import Celery
from config import config

db = SQLAlchemy()
migrate = Migrate()
celery = Celery(__name__)

_flask_app_instance = None

def get_flask_app(config_name=None):
    global _flask_app_instance
    if _flask_app_instance is None:
        if config_name is None:
            config_name = os.getenv('FLASK_ENV', 'default')
        _flask_app_instance = create_app(config_name)
    return _flask_app_instance

class ContextTask(celery.Task):
    abstract = True
    
    def __call__(self, *args, **kwargs):
        app = get_flask_app()
        with app.app_context():
            try:
                return self.run(*args, **kwargs)
            finally:
                db.session.remove()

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
        enable_utc=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        task_ignore_result=False,
        task_track_started=True
    )
    celery.Task = ContextTask
    
    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    
    from app.api import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api')
    
    return app
