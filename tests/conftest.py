import pytest
from app import create_app, db
from app.models import User, Order, SmsTemplate

@pytest.fixture
def app():
    app = create_app('testing')
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()

@pytest.fixture
def test_user(app):
    with app.app_context():
        user = User(
            phone='13800138000',
            name='测试用户',
            user_type='customer'
        )
        user.set_password('test123')
        db.session.add(user)
        db.session.commit()
        
        yield user
        
        db.session.delete(user)
        db.session.commit()

@pytest.fixture
def test_courier(app):
    with app.app_context():
        courier = User(
            phone='13900139000',
            name='快递员张三',
            user_type='courier'
        )
        courier.set_password('test123')
        db.session.add(courier)
        db.session.commit()
        
        yield courier
        
        db.session.delete(courier)
        db.session.commit()

@pytest.fixture
def test_order(app, test_courier):
    with app.app_context():
        order = Order(
            order_no='KD20240101000001ABC',
            sender_name='发件人',
            sender_phone='13800138000',
            sender_address='北京市朝阳区XXX街道XXX号',
            receiver_name='收件人',
            receiver_phone='13900139000',
            receiver_address='上海市浦东新区XXX路XXX号',
            package_type='文件',
            package_weight=1.5,
            status='pending',
            courier_id=test_courier.id
        )
        db.session.add(order)
        db.session.commit()
        
        yield order
        
        db.session.delete(order)
        db.session.commit()

@pytest.fixture
def test_template(app):
    with app.app_context():
        template = SmsTemplate(
            template_code='TEST_TEMPLATE',
            name='测试模板',
            language='zh',
            content='您好，{{name}}，您的订单号是{{order_no}}。',
            variables='["name", "order_no"]',
            is_active=True
        )
        db.session.add(template)
        db.session.commit()
        
        yield template
        
        db.session.delete(template)
        db.session.commit()
