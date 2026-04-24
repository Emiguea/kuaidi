from flask import request, jsonify
from app.api import api
from app import db
from app.models import Order, OrderStatusHistory
from app.services.order_service import OrderService
from app.services.sms_service import SmsService
from app.tasks.notification_tasks import send_pickup_notification, send_order_status_sms

@api.route('/orders', methods=['GET', 'POST'])
def handle_orders():
    if request.method == 'POST':
        data = request.get_json()
        
        is_valid, error = OrderService.validate_order_data(data)
        if not is_valid:
            return jsonify({'success': False, 'message': error}), 400
        
        try:
            order = OrderService.create_order(data)
            
            language = request.args.get('lang', 'zh')
            send_pickup_notification.delay(order.id, language)
            
            return jsonify({
                'success': True,
                'message': '订单创建成功',
                'data': order.to_dict()
            }), 201
        except Exception as e:
            db.session.rollback()
            return jsonify({'success': False, 'message': str(e)}), 500
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    courier_id = request.args.get('courier_id', type=int)
    sender_phone = request.args.get('sender_phone')
    receiver_phone = request.args.get('receiver_phone')
    order_no = request.args.get('order_no')
    
    if page < 1:
        page = 1
    if per_page < 1 or per_page > 100:
        per_page = 20
    
    try:
        query = Order.query
        
        if status:
            query = query.filter_by(status=status)
        if courier_id:
            query = query.filter_by(courier_id=courier_id)
        if sender_phone:
            query = query.filter(Order.sender_phone.like(f'%{sender_phone}%'))
        if receiver_phone:
            query = query.filter(Order.receiver_phone.like(f'%{receiver_phone}%'))
        if order_no:
            query = query.filter(Order.order_no.like(f'%{order_no}%'))
        
        query = query.order_by(Order.created_at.desc())
        
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        orders_data = []
        for order in pagination.items:
            try:
                orders_data.append(order.to_dict())
            except Exception as e:
                orders_data.append({
                    'id': order.id,
                    'order_no': order.order_no,
                    'status': order.status,
                    'error': str(e)
                })
        
        return jsonify({
            'success': True,
            'data': {
                'orders': orders_data,
                'total': pagination.total,
                'pages': pagination.pages,
                'current_page': pagination.page,
                'per_page': per_page,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'message': str(e),
            'traceback': traceback.format_exc()
        }), 500

@api.route('/orders/<int:order_id>', methods=['GET', 'PUT', 'DELETE'])
def handle_order(order_id):
    order = OrderService.get_order_by_id(order_id)
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'data': order.to_dict()
        }), 200
    
    elif request.method == 'PUT':
        data = request.get_json()
        language = request.args.get('lang', 'zh')
        
        new_status = data.get('status')
        if new_status and new_status != order.status:
            description = data.get('status_description')
            location = data.get('location')
            
            OrderService.update_order_status(order_id, new_status, description, location)
            
            send_order_status_sms.delay(order_id, new_status, language)
        
        for key, value in data.items():
            if hasattr(order, key) and key not in ['id', 'order_no', 'created_at']:
                setattr(order, key, value)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '订单更新成功',
            'data': order.to_dict()
        }), 200
    
    elif request.method == 'DELETE':
        language = request.args.get('lang', 'zh')
        OrderService.update_order_status(order_id, 'cancelled', '订单已取消')
        
        send_order_status_sms.delay(order_id, 'cancelled', language)
        
        return jsonify({
            'success': True,
            'message': '订单已取消'
        }), 200

@api.route('/orders/<int:order_id>/status-history', methods=['GET'])
def get_order_status_history(order_id):
    order = OrderService.get_order_by_id(order_id)
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    history = OrderStatusHistory.query.filter_by(order_id=order_id).order_by(
        OrderStatusHistory.created_at.asc()
    ).all()
    
    return jsonify({
        'success': True,
        'data': [h.to_dict() for h in history]
    }), 200

@api.route('/orders/<int:order_id>/assign-courier', methods=['POST'])
def assign_courier(order_id):
    data = request.get_json()
    courier_id = data.get('courier_id')
    language = request.args.get('lang', 'zh')
    
    if not courier_id:
        return jsonify({'success': False, 'message': '缺少快递员ID'}), 400
    
    order = OrderService.assign_courier(order_id, courier_id)
    if not order:
        return jsonify({'success': False, 'message': '订单或快递员不存在'}), 404
    
    send_pickup_notification.delay(order_id, language)
    
    return jsonify({
        'success': True,
        'message': '快递员分配成功',
        'data': order.to_dict()
    }), 200

@api.route('/sms-gateway/incoming', methods=['POST'])
def handle_incoming_sms():
    data = request.get_json() or request.form.to_dict()
    
    sender_phone = data.get('sender_phone') or data.get('from') or data.get('phone')
    sms_content = data.get('content') or data.get('text') or data.get('message')
    
    if not sender_phone or not sms_content:
        return jsonify({
            'success': False,
            'message': '缺少必要参数: sender_phone 或 content'
        }), 400
    
    try:
        order_data = OrderService.parse_sms_order_request(sms_content, sender_phone)
        
        if not order_data.get('sender_phone'):
            order_data['sender_phone'] = sender_phone
        
        is_valid, error = OrderService.validate_order_data(order_data)
        if not is_valid:
            SmsService.send_templated_sms(
                sender_phone,
                'ORDER_VALIDATION_ERROR',
                {'error_message': error},
                language=request.args.get('lang', 'zh')
            )
            return jsonify({
                'success': False,
                'message': f'订单数据验证失败: {error}'
            }), 400
        
        order = OrderService.create_order(order_data)
        
        send_pickup_notification.delay(order.id)
        
        SmsService.send_templated_sms(
            sender_phone,
            'ORDER_CONFIRMATION',
            {
                'order_no': order.order_no,
                'sender_name': order.sender_name,
                'receiver_name': order.receiver_name
            },
            order_id=order.id,
            language=request.args.get('lang', 'zh')
        )
        
        return jsonify({
            'success': True,
            'message': '短信订单处理成功',
            'data': order.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'处理短信订单时发生错误: {str(e)}'
        }), 500

@api.route('/orders/by-no/<order_no>', methods=['GET'])
def get_order_by_no(order_no):
    order = OrderService.get_order_by_no(order_no)
    if not order:
        return jsonify({'success': False, 'message': '订单不存在'}), 404
    
    return jsonify({
        'success': True,
        'data': order.to_dict()
    }), 200
