from app import create_app, db
from app.models import User, Order, SmsTemplate, SmsLog

app = create_app('default')

@app.shell_context_processor
def make_shell_context():
    return {'db': db, 'User': User, 'Order': Order, 'SmsTemplate': SmsTemplate, 'SmsLog': SmsLog}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
