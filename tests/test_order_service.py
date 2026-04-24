import pytest
from app import db
from app.models import Order, OrderStatusHistory
from app.services.order_service import OrderService

class TestOrderService:
    def test_generate_order_no(self):
        order_no = OrderService.generate_order_no()
        assert order_no.startswith('KD')
        assert len(order_no) > 10
    
    def test_create_order(self, app, test_courier):
        with app.app_context():
            order_data = {
                'sender_name': '测试发件人',
                'sender_phone': '13800138000',
                'sender_address': '北京市朝阳区测试地址',
                'receiver_name': '测试收件人',
                'receiver_phone': '13900139000',
                'receiver_address': '上海市浦东新区测试地址',
                'package_type': '文件',
                'package_weight': 2.5
            }
            
            order = OrderService.create_order(order_data)
            
            assert order.id is not None
            assert order.order_no.startswith('KD')
            assert order.sender_name == '测试发件人'
            assert order.receiver_name == '测试收件人'
            assert order.status == 'pending'
            
            status_history = OrderStatusHistory.query.filter_by(order_id=order.id).first()
            assert status_history is not None
            assert status_history.status == 'pending'
    
    def test_get_order_by_id(self, app, test_order):
        with app.app_context():
            order = OrderService.get_order_by_id(test_order.id)
            assert order is not None
            assert order.id == test_order.id
    
    def test_get_order_by_no(self, app, test_order):
        with app.app_context():
            order = OrderService.get_order_by_no(test_order.order_no)
            assert order is not None
            assert order.order_no == test_order.order_no
    
    def test_update_order_status(self, app, test_order):
        with app.app_context():
            updated_order = OrderService.update_order_status(
                test_order.id,
                'picked',
                '快递员已取件',
                '北京市朝阳区'
            )
            
            assert updated_order.status == 'picked'
            
            history = OrderStatusHistory.query.filter_by(
                order_id=test_order.id,
                status='picked'
            ).first()
            
            assert history is not None
            assert history.description == '快递员已取件'
            assert history.location == '北京市朝阳区'
    
    def test_assign_courier(self, app):
        with app.app_context():
            from app.models import User
            
            courier = User(
                phone='18800188000',
                name='新快递员',
                user_type='courier'
            )
            db.session.add(courier)
            db.session.commit()
            
            order = Order(
                order_no='KD20240101000002XYZ',
                sender_name='发件人',
                sender_phone='13800138000',
                sender_address='地址1',
                receiver_name='收件人',
                receiver_phone='13900139000',
                receiver_address='地址2',
                status='pending'
            )
            db.session.add(order)
            db.session.commit()
            
            updated_order = OrderService.assign_courier(order.id, courier.id)
            
            assert updated_order.courier_id == courier.id
    
    def test_validate_order_data_valid(self):
        valid_data = {
            'sender_name': '张三',
            'sender_phone': '13800138000',
            'sender_address': '北京市朝阳区',
            'receiver_name': '李四',
            'receiver_phone': '13900139000',
            'receiver_address': '上海市浦东新区'
        }
        
        is_valid, error = OrderService.validate_order_data(valid_data)
        assert is_valid is True
        assert error is None
    
    def test_validate_order_data_invalid(self):
        invalid_data = {
            'sender_name': '张三',
            'sender_phone': '13800138000'
        }
        
        is_valid, error = OrderService.validate_order_data(invalid_data)
        assert is_valid is False
        assert error is not None
    
    def test_parse_sms_order_request(self):
        sms_content = """
发件人: 张三
发件电话: 13800138000
发件地址: 北京市朝阳区XXX街道
收件人: 李四
收件电话: 13900139000
收件地址: 上海市浦东新区XXX路
物品类型: 文件
重量: 2.5kg
"""
        
        order_data = OrderService.parse_sms_order_request(sms_content, '13800138000')
        
        assert order_data['sender_name'] == '张三'
        assert order_data['sender_phone'] == '13800138000'
        assert order_data['sender_address'] == '北京市朝阳区XXX街道'
        assert order_data['receiver_name'] == '李四'
        assert order_data['receiver_phone'] == '13900139000'
        assert order_data['receiver_address'] == '上海市浦东新区XXX路'
        assert order_data['package_type'] == '文件'
        assert order_data['package_weight'] == 2.5
