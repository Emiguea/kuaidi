from flask import request, jsonify
from app.api import api
from app import db
from app.models import SmsLog
from app.services.sms_service import SmsService
from app.tasks.notification_tasks import send_custom_sms, batch_send_status_notifications

@api.route('/notifications', methods=['GET', 'POST'])
def handle_notifications():
    if request.method == 'POST':
        data = request.get_json()
        
        phone = data.get('phone')
        template_code = data.get('template_code')
        variables = data.get('variables', {})
        order_id = data.get('order_id')
        language = data.get('language', 'zh')
        
        if not phone or not template_code:
            return jsonify({'success': False, 'message': '缺少必要参数: phone 或 template_code'}), 400
        
        async_send = data.get('async', True)
        
        if async_send:
            task = send_custom_sms.delay(phone, template_code, variables, order_id, language)
            return jsonify({
                'success': True,
                'message': '短信发送任务已提交',
                'task_id': task.id
            }), 202
        else:
            success, response = SmsService.send_templated_sms(
                phone, template_code, variables, order_id, language
            )
            if success:
                return jsonify({
                    'success': True,
                    'message': '短信发送成功',
                    'response': response
                }), 200
            else:
                return jsonify({
                    'success': False,
                    'message': '短信发送失败',
                    'error': response
                }), 500
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    order_id = request.args.get('order_id', type=int)
    phone = request.args.get('phone')
    status = request.args.get('status')
    template_code = request.args.get('template_code')
    
    filters = {}
    if order_id:
        filters['order_id'] = order_id
    if phone:
        filters['phone'] = phone
    if status:
        filters['status'] = status
    if template_code:
        filters['template_code'] = template_code
    
    pagination = SmsService.get_sms_logs(filters, page, per_page)
    
    return jsonify({
        'success': True,
        'data': {
            'notifications': [log.to_dict() for log in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': pagination.page
        }
    }), 200

@api.route('/notifications/<int:notification_id>', methods=['GET'])
def handle_notification(notification_id):
    sms_log = SmsLog.query.get(notification_id)
    if not sms_log:
        return jsonify({'success': False, 'message': '通知记录不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': sms_log.to_dict()
    }), 200

@api.route('/notifications/batch-send', methods=['POST'])
def batch_send_notifications():
    data = request.get_json()
    
    order_ids = data.get('order_ids')
    new_status = data.get('status')
    
    if not order_ids or not new_status:
        return jsonify({'success': False, 'message': '缺少必要参数: order_ids 或 status'}), 400
    
    if not isinstance(order_ids, list):
        return jsonify({'success': False, 'message': 'order_ids 必须是数组'}), 400
    
    task = batch_send_status_notifications.delay(order_ids, new_status)
    
    return jsonify({
        'success': True,
        'message': '批量通知任务已提交',
        'task_id': task.id
    }), 202

@api.route('/notifications/resend/<int:notification_id>', methods=['POST'])
def resend_notification(notification_id):
    sms_log = SmsLog.query.get(notification_id)
    if not sms_log:
        return jsonify({'success': False, 'message': '通知记录不存在'}), 404
    
    if sms_log.status == 'sent':
        return jsonify({'success': False, 'message': '该通知已成功发送，无需重发'}), 400
    
    if sms_log.template_code:
        task = send_custom_sms.delay(
            sms_log.phone,
            sms_log.template_code,
            {},
            sms_log.order_id,
            sms_log.language or 'zh'
        )
        return jsonify({
            'success': True,
            'message': '重发任务已提交',
            'task_id': task.id
        }), 202
    else:
        success, response = SmsService.send_sms_via_gateway(sms_log.phone, sms_log.content)
        new_status = 'sent' if success else 'failed'
        SmsService.update_sms_log_status(notification_id, new_status, response)
        
        if success:
            return jsonify({
                'success': True,
                'message': '短信重发成功'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': '短信重发失败',
                'error': response
            }), 500

@api.route('/notifications/send-raw', methods=['POST'])
def send_raw_sms():
    data = request.get_json()
    
    phone = data.get('phone')
    content = data.get('content')
    order_id = data.get('order_id')
    
    if not phone or not content:
        return jsonify({'success': False, 'message': '缺少必要参数: phone 或 content'}), 400
    
    sms_log = SmsService.create_sms_log(order_id, phone, None, content)
    
    success, response = SmsService.send_sms_via_gateway(phone, content)
    
    status = 'sent' if success else 'failed'
    SmsService.update_sms_log_status(sms_log.id, status, response)
    
    if success:
        return jsonify({
            'success': True,
            'message': '短信发送成功',
            'log_id': sms_log.id
        }), 200
    else:
        return jsonify({
            'success': False,
            'message': '短信发送失败',
            'error': response,
            'log_id': sms_log.id
        }), 500
