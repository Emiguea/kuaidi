from app import create_app, db
from app.models import User, Order, SmsTemplate, OrderStatusHistory, SmsLog
from app.services.sms_service import SmsService
import json

def init_database():
    app = create_app('development')
    
    with app.app_context():
        print('Creating database tables...')
        db.create_all()
        print('Database tables created successfully.')
        
        print('\nCreating default templates...')
        default_templates = [
            {
                'template_code': 'ORDER_CONFIRMATION',
                'name': '订单确认通知',
                'language': 'zh',
                'content': '尊敬的{{sender_name}}，您的快递订单已创建成功！\n订单号：{{order_no}}\n收件人：{{receiver_name}}\n我们会尽快安排快递员上门取件。',
                'variables': ['order_no', 'sender_name', 'receiver_name']
            },
            {
                'template_code': 'ORDER_CONFIRMATION',
                'name': 'Order Confirmation',
                'language': 'en',
                'content': 'Dear {{sender_name}}, your express order has been created successfully!\nOrder No: {{order_no}}\nReceiver: {{receiver_name}}\nWe will arrange a courier to pick up your package soon.',
                'variables': ['order_no', 'sender_name', 'receiver_name']
            },
            {
                'template_code': 'PICKUP_NOTIFICATION',
                'name': '取件通知（快递员）',
                'language': 'zh',
                'content': '【取件通知】\n订单号：{{order_no}}\n发件人：{{sender_name}}\n地址：{{sender_address}}\n收件人：{{receiver_name}}\n地址：{{receiver_address}}\n请尽快上门取件。',
                'variables': ['order_no', 'sender_name', 'sender_address', 'receiver_name', 'receiver_address']
            },
            {
                'template_code': 'ORDER_PICKED_SENDER',
                'name': '已取件通知（发件人）',
                'language': 'zh',
                'content': '尊敬的{{sender_name}}，您的订单{{order_no}}已被快递员取件，正在运往目的地。',
                'variables': ['order_no', 'sender_name']
            },
            {
                'template_code': 'ORDER_PICKED_RECEIVER',
                'name': '已取件通知（收件人）',
                'language': 'zh',
                'content': '尊敬的{{receiver_name}}，您有一个来自{{sender_name}}的快递正在运送中，订单号：{{order_no}}，请保持手机畅通。',
                'variables': ['order_no', 'sender_name', 'receiver_name']
            },
            {
                'template_code': 'ORDER_IN_TRANSIT_SENDER',
                'name': '运输中通知（发件人）',
                'language': 'zh',
                'content': '尊敬的{{sender_name}}，您的订单{{order_no}}正在运输中，请耐心等待。',
                'variables': ['order_no', 'sender_name']
            },
            {
                'template_code': 'ORDER_IN_TRANSIT_RECEIVER',
                'name': '运输中通知（收件人）',
                'language': 'zh',
                'content': '尊敬的{{receiver_name}}，您的快递（订单号：{{order_no}}）正在运输中，即将送达。',
                'variables': ['order_no', 'receiver_name']
            },
            {
                'template_code': 'ORDER_DELIVERED_SENDER',
                'name': '已送达通知（发件人）',
                'language': 'zh',
                'content': '尊敬的{{sender_name}}，您的订单{{order_no}}已成功送达{{receiver_name}}，感谢您使用我们的服务！',
                'variables': ['order_no', 'sender_name', 'receiver_name']
            },
            {
                'template_code': 'ORDER_DELIVERED_RECEIVER',
                'name': '已送达通知（收件人）',
                'language': 'zh',
                'content': '尊敬的{{receiver_name}}，您的快递（订单号：{{order_no}}）已送达，请查收！',
                'variables': ['order_no', 'receiver_name']
            },
            {
                'template_code': 'ORDER_CANCELLED_SENDER',
                'name': '订单取消通知（发件人）',
                'language': 'zh',
                'content': '尊敬的{{sender_name}}，您的订单{{order_no}}已取消。如有疑问，请联系客服。',
                'variables': ['order_no', 'sender_name']
            },
            {
                'template_code': 'ORDER_VALIDATION_ERROR',
                'name': '订单验证错误',
                'language': 'zh',
                'content': '您的快递订单信息有误：{{error_message}}\n请检查后重新发送。',
                'variables': ['error_message']
            }
        ]
        
        created_count = 0
        for template_data in default_templates:
            existing = SmsTemplate.query.filter_by(
                template_code=template_data['template_code'],
                language=template_data['language']
            ).first()
            
            if existing:
                continue
            
            try:
                SmsService.create_template(template_data)
                created_count += 1
                print(f'  Created template: {template_data["template_code"]} ({template_data["language"]})')
            except Exception as e:
                print(f'  Failed to create template {template_data["template_code"]}: {e}')
        
        print(f'\nCreated {created_count} default templates.')
        
        print('\nCreating test users...')
        
        test_customer = User.query.filter_by(phone='13800138000').first()
        if not test_customer:
            test_customer = User(
                phone='13800138000',
                name='测试客户',
                user_type='customer'
            )
            test_customer.set_password('test123')
            db.session.add(test_customer)
            print('  Created test customer: 13800138000')
        else:
            print('  Test customer already exists')
        
        test_courier = User.query.filter_by(phone='13900139000').first()
        if not test_courier:
            test_courier = User(
                phone='13900139000',
                name='测试快递员',
                user_type='courier'
            )
            test_courier.set_password('test123')
            db.session.add(test_courier)
            print('  Created test courier: 13900139000')
        else:
            print('  Test courier already exists')
        
        db.session.commit()
        print('\nDatabase initialization completed!')

if __name__ == '__main__':
    init_database()
