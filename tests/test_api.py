import pytest
import json

class TestMainRoutes:
    def test_index_route(self, client):
        response = client.get('/')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'message' in data
        assert 'Welcome' in data['message']
    
    def test_health_route(self, client):
        response = client.get('/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'

class TestOrderAPI:
    def test_create_order(self, client):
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
        
        response = client.post(
            '/api/orders',
            data=json.dumps(order_data),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'order_no' in data['data']
    
    def test_create_order_missing_fields(self, client):
        order_data = {
            'sender_name': '测试发件人',
            'sender_phone': '13800138000'
        }
        
        response = client.post(
            '/api/orders',
            data=json.dumps(order_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] is False
    
    def test_get_orders(self, client):
        response = client.get('/api/orders')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'orders' in data['data']
    
    def test_get_order_by_id(self, client, app, test_order):
        with app.app_context():
            response = client.get(f'/api/orders/{test_order.id}')
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['data']['id'] == test_order.id
    
    def test_get_order_not_found(self, client):
        response = client.get('/api/orders/99999')
        assert response.status_code == 404
        data = json.loads(response.data)
        assert data['success'] is False

class TestTemplateAPI:
    def test_get_templates(self, client):
        response = client.get('/api/templates')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
    
    def test_create_template(self, client):
        template_data = {
            'template_code': 'API_TEST_TEMPLATE',
            'name': 'API测试模板',
            'language': 'zh',
            'content': '这是API测试模板，{{name}}',
            'variables': ['name']
        }
        
        response = client.post(
            '/api/templates',
            data=json.dumps(template_data),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['success'] is True
    
    def test_render_template(self, client, app, test_template):
        with app.app_context():
            render_data = {
                'template_code': 'TEST_TEMPLATE',
                'language': 'zh',
                'variables': {
                    'name': '测试用户',
                    'order_no': 'KD123456'
                }
            }
            
            response = client.post(
                '/api/templates/render',
                data=json.dumps(render_data),
                content_type='application/json'
            )
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'rendered_content' in data['data']
            assert '测试用户' in data['data']['rendered_content']
    
    def test_get_supported_languages(self, client):
        response = client.get('/api/templates/languages')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        assert 'supported_languages' in data['data']

class TestSmsGatewayAPI:
    def test_incoming_sms_valid(self, client):
        sms_data = {
            'sender_phone': '13800138000',
            'content': """
发件人: 张三
发件电话: 13800138000
发件地址: 北京市朝阳区
收件人: 李四
收件电话: 13900139000
收件地址: 上海市浦东新区
"""
        }
        
        response = client.post(
            '/api/sms-gateway/incoming',
            data=json.dumps(sms_data),
            content_type='application/json'
        )
        
        assert response.status_code == 201
        data = json.loads(response.data)
        assert data['success'] is True
    
    def test_incoming_sms_missing_fields(self, client):
        sms_data = {
            'sender_phone': '13800138000'
        }
        
        response = client.post(
            '/api/sms-gateway/incoming',
            data=json.dumps(sms_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] is False

class TestNotificationAPI:
    def test_get_notifications(self, client):
        response = client.get('/api/notifications')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
    
    def test_send_raw_sms_missing_fields(self, client):
        sms_data = {
            'phone': '13800138000'
        }
        
        response = client.post(
            '/api/notifications/send-raw',
            data=json.dumps(sms_data),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] is False
