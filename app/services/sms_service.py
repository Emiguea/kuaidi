import json
from datetime import datetime
import requests
from app import db
from app.models import SmsTemplate, SmsLog
from app.services.sms_gateway_adapters import SmsAdapterFactory
from flask import current_app

class SmsService:
    _adapter = None
    
    @classmethod
    def _get_adapter(cls):
        if cls._adapter is None:
            adapter_type = current_app.config.get('SMS_ADAPTER_TYPE', 'default')
            
            if adapter_type == 'aliyun':
                cls._adapter = SmsAdapterFactory.get_adapter(
                    'aliyun',
                    access_key_id=current_app.config.get('ALIYUN_ACCESS_KEY_ID'),
                    access_key_secret=current_app.config.get('ALIYUN_ACCESS_KEY_SECRET'),
                    sign_name=current_app.config.get('ALIYUN_SIGN_NAME'),
                    template_code=current_app.config.get('ALIYUN_TEMPLATE_CODE')
                )
            elif adapter_type == 'tencent':
                cls._adapter = SmsAdapterFactory.get_adapter(
                    'tencent',
                    secret_id=current_app.config.get('TENCENT_SECRET_ID'),
                    secret_key=current_app.config.get('TENCENT_SECRET_KEY'),
                    sdk_app_id=current_app.config.get('TENCENT_SDK_APP_ID'),
                    sign_name=current_app.config.get('TENCENT_SIGN_NAME')
                )
            else:
                cls._adapter = SmsAdapterFactory.get_adapter('default')
        
        return cls._adapter
    
    @staticmethod
    def get_template(template_code, language='zh'):
        return SmsTemplate.query.filter_by(
            template_code=template_code,
            language=language,
            is_active=True
        ).first()
    
    @staticmethod
    def render_template(template, variables):
        content = template.content
        if variables:
            for key, value in variables.items():
                placeholder = f'{{{{{key}}}}}'
                content = content.replace(placeholder, str(value))
        return content
    
    @staticmethod
    def create_sms_log(order_id, phone, template_code, content, language='zh'):
        sms_log = SmsLog(
            order_id=order_id,
            phone=phone,
            template_code=template_code,
            content=content,
            language=language,
            status='pending'
        )
        db.session.add(sms_log)
        db.session.commit()
        return sms_log
    
    @staticmethod
    def update_sms_log_status(sms_log_id, status, gateway_response=None):
        sms_log = SmsLog.query.get(sms_log_id)
        if not sms_log:
            return None
        
        sms_log.status = status
        if gateway_response:
            sms_log.gateway_response = json.dumps(gateway_response, ensure_ascii=False)
        if status == 'sent':
            sms_log.sent_at = datetime.utcnow()
        
        db.session.commit()
        return sms_log
    
    @staticmethod
    def send_sms_via_gateway(phone, content, **kwargs):
        adapter = SmsService._get_adapter()
        return adapter.send_sms(phone, content, **kwargs)
    
    @staticmethod
    def send_templated_sms(phone, template_code, variables=None, order_id=None, language='zh'):
        template = SmsService.get_template(template_code, language)
        if not template:
            return False, f'Template not found: {template_code} (language: {language})'
        
        content = SmsService.render_template(template, variables or {})
        
        sms_log = SmsService.create_sms_log(order_id, phone, template_code, content, language)
        
        success, response = SmsService.send_sms_via_gateway(phone, content)
        
        status = 'sent' if success else 'failed'
        SmsService.update_sms_log_status(sms_log.id, status, response)
        
        return success, response
    
    @staticmethod
    def get_all_templates(language=None):
        query = SmsTemplate.query.filter_by(is_active=True)
        if language:
            query = query.filter_by(language=language)
        return query.all()
    
    @staticmethod
    def create_template(data):
        template = SmsTemplate(
            template_code=data.get('template_code'),
            name=data.get('name'),
            language=data.get('language', 'zh'),
            subject=data.get('subject'),
            content=data.get('content'),
            variables=json.dumps(data.get('variables', []), ensure_ascii=False) if data.get('variables') else None
        )
        db.session.add(template)
        db.session.commit()
        return template
    
    @staticmethod
    def update_template(template_id, data):
        template = SmsTemplate.query.get(template_id)
        if not template:
            return None
        
        for key, value in data.items():
            if hasattr(template, key) and key != 'id':
                if key == 'variables' and value:
                    setattr(template, key, json.dumps(value, ensure_ascii=False))
                else:
                    setattr(template, key, value)
        
        db.session.commit()
        return template
    
    @staticmethod
    def get_sms_logs(filters=None, page=1, per_page=20):
        query = SmsLog.query
        
        if filters:
            if filters.get('order_id'):
                query = query.filter_by(order_id=filters.get('order_id'))
            if filters.get('phone'):
                query = query.filter_by(phone=filters.get('phone'))
            if filters.get('status'):
                query = query.filter_by(status=filters.get('status'))
            if filters.get('template_code'):
                query = query.filter_by(template_code=filters.get('template_code'))
        
        return query.order_by(SmsLog.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
