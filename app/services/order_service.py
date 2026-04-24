from datetime import datetime
import uuid
from app import db
from app.models import Order, OrderStatusHistory, User
from flask import current_app

class OrderService:
    @staticmethod
    def generate_order_no():
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        random_suffix = str(uuid.uuid4().hex)[:6].upper()
        return f'KD{timestamp}{random_suffix}'
    
    @staticmethod
    def create_order(data):
        order_no = OrderService.generate_order_no()
        
        order = Order(
            order_no=order_no,
            sender_name=data.get('sender_name'),
            sender_phone=data.get('sender_phone'),
            sender_address=data.get('sender_address'),
            receiver_name=data.get('receiver_name'),
            receiver_phone=data.get('receiver_phone'),
            receiver_address=data.get('receiver_address'),
            package_type=data.get('package_type'),
            package_weight=data.get('package_weight'),
            package_size=data.get('package_size'),
            status='pending'
        )
        
        db.session.add(order)
        db.session.flush()
        
        status_history = OrderStatusHistory(
            order_id=order.id,
            status='pending',
            description='订单已创建，等待取件'
        )
        db.session.add(status_history)
        
        db.session.commit()
        return order
    
    @staticmethod
    def get_order_by_id(order_id):
        return Order.query.get(order_id)
    
    @staticmethod
    def get_order_by_no(order_no):
        return Order.query.filter_by(order_no=order_no).first()
    
    @staticmethod
    def update_order_status(order_id, new_status, description=None, location=None):
        order = Order.query.get(order_id)
        if not order:
            return None
        
        order.status = new_status
        
        status_history = OrderStatusHistory(
            order_id=order.id,
            status=new_status,
            description=description,
            location=location
        )
        db.session.add(status_history)
        db.session.commit()
        
        return order
    
    @staticmethod
    def assign_courier(order_id, courier_id):
        order = Order.query.get(order_id)
        courier = User.query.get(courier_id)
        
        if not order or not courier:
            return None
        
        if courier.user_type != 'courier':
            return None
        
        order.courier_id = courier_id
        db.session.commit()
        
        return order
    
    @staticmethod
    def get_orders_by_status(status, page=1, per_page=20):
        return Order.query.filter_by(status=status).paginate(
            page=page, per_page=per_page, error_out=False
        )
    
    @staticmethod
    def get_orders_by_courier(courier_id, page=1, per_page=20):
        return Order.query.filter_by(courier_id=courier_id).paginate(
            page=page, per_page=per_page, error_out=False
        )
    
    @staticmethod
    def parse_sms_order_request(sms_content, sender_phone):
        lines = sms_content.strip().split('\n')
        data = {
            'sender_phone': sender_phone
        }
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.startswith('发件人:') or line.startswith('发件人：'):
                data['sender_name'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('发件电话:') or line.startswith('发件电话：'):
                data['sender_phone'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('发件地址:') or line.startswith('发件地址：'):
                data['sender_address'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('收件人:') or line.startswith('收件人：'):
                data['receiver_name'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('收件电话:') or line.startswith('收件电话：'):
                data['receiver_phone'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('收件地址:') or line.startswith('收件地址：'):
                data['receiver_address'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('物品类型:') or line.startswith('物品类型：'):
                data['package_type'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
            elif line.startswith('重量:') or line.startswith('重量：'):
                weight_str = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
                try:
                    data['package_weight'] = float(weight_str.replace('kg', '').replace('公斤', ''))
                except (ValueError, AttributeError):
                    pass
            elif line.startswith('尺寸:') or line.startswith('尺寸：'):
                data['package_size'] = line.split(':', 1)[1].strip() if ':' in line else line.split('：', 1)[1].strip()
        
        return data
    
    @staticmethod
    def validate_order_data(data):
        required_fields = ['sender_name', 'sender_phone', 'sender_address',
                          'receiver_name', 'receiver_phone', 'receiver_address']
        
        for field in required_fields:
            if not data.get(field):
                return False, f'缺少必填字段: {field}'
        
        return True, None
