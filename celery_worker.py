import os
from app import create_app, celery
from app.tasks.notification_tasks import send_pickup_notification, send_order_status_sms, send_custom_sms

app = create_app(os.getenv('FLASK_ENV') or 'default')

if __name__ == '__main__':
    celery.start()
