from flask import request, jsonify
from app.api import api
from app import db
from app.models import SmsTemplate
from app.services.sms_service import SmsService
from flask import current_app

@api.route('/templates', methods=['GET', 'POST'])
def handle_templates():
    if request.method == 'POST':
        data = request.get_json()
        
        required_fields = ['template_code', 'name', 'content']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'message': f'缺少必填字段: {field}'}), 400
        
        existing = SmsTemplate.query.filter_by(
            template_code=data.get('template_code'),
            language=data.get('language', 'zh')
        ).first()
        
        if existing:
            return jsonify({
                'success': False,
                'message': f'该语言的模板已存在: {data.get("template_code")}'
            }), 400
        
        try:
            template = SmsService.create_template(data)
            return jsonify({
                'success': True,
                'message': '模板创建成功',
                'data': template.to_dict()
            }), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500
    
    language = request.args.get('language')
    template_code = request.args.get('template_code')
    
    if template_code and language:
        template = SmsService.get_template(template_code, language)
        if not template:
            return jsonify({'success': False, 'message': '模板不存在'}), 404
        return jsonify({
            'success': True,
            'data': template.to_dict()
        }), 200
    
    templates = SmsService.get_all_templates(language)
    
    return jsonify({
        'success': True,
        'data': [t.to_dict() for t in templates]
    }), 200

@api.route('/templates/<int:template_id>', methods=['GET', 'PUT', 'DELETE'])
def handle_template(template_id):
    template = SmsTemplate.query.get(template_id)
    if not template:
        return jsonify({'success': False, 'message': '模板不存在'}), 404
    
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'data': template.to_dict()
        }), 200
    
    elif request.method == 'PUT':
        data = request.get_json()
        
        try:
            updated_template = SmsService.update_template(template_id, data)
            return jsonify({
                'success': True,
                'message': '模板更新成功',
                'data': updated_template.to_dict()
            }), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500
    
    elif request.method == 'DELETE':
        template.is_active = False
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '模板已禁用'
        }), 200

@api.route('/templates/render', methods=['POST'])
def render_template():
    data = request.get_json()
    
    template_code = data.get('template_code')
    language = data.get('language', 'zh')
    variables = data.get('variables', {})
    
    if not template_code:
        return jsonify({'success': False, 'message': '缺少 template_code 参数'}), 400
    
    template = SmsService.get_template(template_code, language)
    if not template:
        return jsonify({'success': False, 'message': '模板不存在'}), 404
    
    try:
        rendered_content = SmsService.render_template(template, variables)
        return jsonify({
            'success': True,
            'data': {
                'template_code': template_code,
                'language': language,
                'original_content': template.content,
                'rendered_content': rendered_content,
                'variables': variables
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@api.route('/templates/languages', methods=['GET'])
def get_supported_languages():
    supported_languages = current_app.config.get('SUPPORTED_LANGUAGES', ['zh', 'en'])
    default_language = current_app.config.get('DEFAULT_LANGUAGE', 'zh')
    
    return jsonify({
        'success': True,
        'data': {
            'supported_languages': supported_languages,
            'default_language': default_language
        }
    }), 200

@api.route('/templates/by-code/<template_code>', methods=['GET'])
def get_templates_by_code(template_code):
    templates = SmsTemplate.query.filter_by(
        template_code=template_code,
        is_active=True
    ).all()
    
    if not templates:
        return jsonify({'success': False, 'message': '模板不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': {
            'template_code': template_code,
            'languages': {t.language: t.to_dict() for t in templates}
        }
    }), 200

@api.route('/templates/defaults', methods=['POST'])
def create_default_templates():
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
    errors = []
    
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
        except Exception as e:
            errors.append({
                'template_code': template_data['template_code'],
                'language': template_data['language'],
                'error': str(e)
            })
    
    return jsonify({
        'success': True,
        'message': f'成功创建 {created_count} 个默认模板',
        'created_count': created_count,
        'errors': errors
    }), 200
