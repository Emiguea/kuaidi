from celery import shared_task
from flask import current_app
from app import create_app, db
from app.models import Order, User, SmsTemplate
from app.services.sms_service import SmsService
from app.services.order_service import OrderService

@shared_task(bind=True)
def send_pickup_notification(self, order_id):
    app = create_app('default')
    with app.app_context():
        try:
            order = OrderService.get_order_by_id(order_id)
            if not order:
                return {'status': 'failed', 'error': 'Order not found'}
            
            courier = None
            if order.courier_id:
                courier = User.query.get(order.courier_id)
            
            if courier:
                template = SmsService.get_template('PICKUP_NOTIFICATION', 'zh')
                if template:
                    variables = {
                        'order_no': order.order_no,
                        'sender_name': order.sender_name,
                        'sender_address': order.sender_address,
                        'receiver_name': order.receiver_name,
                        'receiver_address': order.receiver_address
                    }
                    
                    SmsService.send_templated_sms(
                        courier.phone,
                        'PICKUP_NOTIFICATION',
                        variables,
                        order_id=order.id,
                        language='zh'
                    )
                    
                    return {'status': 'success', 'message': f'Pickup notification sent to courier {courier.phone}'}
                else:
                    return {'status': 'failed', 'error': 'Template PICKUP_NOTIFICATION not found'}
            else:
                return {'status': 'info', 'message': 'No courier assigned to this order yet'}
                
        except Exception as e:
            db.session.rollback()
            return {'status': 'failed', 'error': str(e)}

@shared_task(bind=True)
def send_order_status_sms(self, order_id, new_status):
    app = create_app('default')
    with app.app_context():
        try:
            order = OrderService.get_order_by_id(order_id)
            if not order:
                return {'status': 'failed', 'error': 'Order not found'}
            
            template_mapping = {
                'picked': 'ORDER_PICKED',
                'in_transit': 'ORDER_IN_TRANSIT',
                'delivered': 'ORDER_DELIVERED',
                'cancelled': 'ORDER_CANCELLED'
            }
            
            template_code = template_mapping.get(new_status)
            if not template_code:
                return {'status': 'info', 'message': f'No template mapped for status: {new_status}'}
            
            variables = {
                'order_no': order.order_no,
                'sender_name': order.sender_name,
                'receiver_name': order.receiver_name,
                'status': new_status
            }
            
            results = []
            
            sender_template = SmsService.get_template(template_code + '_SENDER', 'zh')
            if sender_template:
                success, response = SmsService.send_templated_sms(
                    order.sender_phone,
                    template_code + '_SENDER',
                    variables,
                    order_id=order.id,
                    language='zh'
                )
                results.append({'recipient': 'sender', 'phone': order.sender_phone, 'success': success})
            else:
                success, response = SmsService.send_templated_sms(
                    order.sender_phone,
                    template_code,
                    variables,
                    order_id=order.id,
                    language='zh'
                )
                results.append({'recipient': 'sender', 'phone': order.sender_phone, 'success': success})
            
            receiver_template = SmsService.get_template(template_code + '_RECEIVER', 'zh')
            if receiver_template:
                success, response = SmsService.send_templated_sms(
                    order.receiver_phone,
                    template_code + '_RECEIVER',
                    variables,
                    order_id=order.id,
                    language='zh'
                )
                results.append({'recipient': 'receiver', 'phone': order.receiver_phone, 'success': success})
            else:
                success, response = SmsService.send_templated_sms(
                    order.receiver_phone,
                    template_code,
                    variables,
                    order_id=order.id,
                    language='zh'
                )
                results.append({'recipient': 'receiver', 'phone': order.receiver_phone, 'success': success})
            
            return {'status': 'success', 'results': results}
                
        except Exception as e:
            db.session.rollback()
            return {'status': 'failed', 'error': str(e)}

@shared_task(bind=True)
def send_custom_sms(self, phone, template_code, variables=None, order_id=None, language='zh'):
    app = create_app('default')
    with app.app_context():
        try:
            success, response = SmsService.send_templated_sms(
                phone,
                template_code,
                variables or {},
                order_id=order_id,
                language=language
            )
            
            if success:
                return {'status': 'success', 'message': 'SMS sent successfully'}
            else:
                return {'status': 'failed', 'error': response}
                
        except Exception as e:
            return {'status': 'failed', 'error': str(e)}

@shared_task(bind=True)
def batch_send_status_notifications(self, order_ids, new_status):
    app = create_app('default')
    with app.app_context():
        results = []
        for order_id in order_ids:
            try:
                result = send_order_status_sms(order_id, new_status)
                results.append({'order_id': order_id, 'result': result})
            except Exception as e:
                results.append({'order_id': order_id, 'error': str(e)})
        
        return {'status': 'completed', 'results': results}
