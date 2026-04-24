import os
from app import get_flask_app, celery
from app.tasks import notification_tasks

flask_app = get_flask_app(os.getenv('FLASK_ENV') or 'default')

if __name__ == '__main__':
    celery.start()
