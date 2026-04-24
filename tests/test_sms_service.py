import pytest
import json
from app import db
from app.models import SmsTemplate, SmsLog
from app.services.sms_service import SmsService

class TestSmsService:
    def test_get_template(self, app, test_template):
        with app.app_context():
            template = SmsService.get_template('TEST_TEMPLATE', 'zh')
            assert template is not None
            assert template.template_code == 'TEST_TEMPLATE'
            assert template.language == 'zh'
    
    def test_get_template_not_found(self, app):
        with app.app_context():
            template = SmsService.get_template('NON_EXISTENT', 'zh')
            assert template is None
    
    def test_render_template(self, app, test_template):
        with app.app_context():
            variables = {
                'name': '张三',
                'order_no': 'KD20240101000001'
            }
            
            rendered = SmsService.render_template(test_template, variables)
            
            assert '张三' in rendered
            assert 'KD20240101000001' in rendered
            assert '{{name}}' not in rendered
            assert '{{order_no}}' not in rendered
    
    def test_create_sms_log(self, app):
        with app.app_context():
            sms_log = SmsService.create_sms_log(
                order_id=1,
                phone='13800138000',
                template_code='TEST_TEMPLATE',
                content='测试短信内容',
                language='zh'
            )
            
            assert sms_log.id is not None
            assert sms_log.phone == '13800138000'
            assert sms_log.template_code == 'TEST_TEMPLATE'
            assert sms_log.status == 'pending'
    
    def test_update_sms_log_status(self, app):
        with app.app_context():
            sms_log = SmsLog(
                phone='13800138000',
                content='测试短信',
                status='pending'
            )
            db.session.add(sms_log)
            db.session.commit()
            
            updated_log = SmsService.update_sms_log_status(
                sms_log.id,
                'sent',
                {'code': 'success', 'message': '发送成功'}
            )
            
            assert updated_log.status == 'sent'
            assert updated_log.sent_at is not None
            assert updated_log.gateway_response is not None
    
    def test_create_template(self, app):
        with app.app_context():
            template_data = {
                'template_code': 'NEW_TEMPLATE',
                'name': '新模板',
                'language': 'zh',
                'content': '这是一个新模板，变量：{{var1}}',
                'variables': ['var1']
            }
            
            template = SmsService.create_template(template_data)
            
            assert template.id is not None
            assert template.template_code == 'NEW_TEMPLATE'
            assert template.is_active is True
    
    def test_update_template(self, app, test_template):
        with app.app_context():
            update_data = {
                'name': '更新后的模板名称',
                'content': '更新后的内容：{{new_var}}',
                'variables': ['new_var']
            }
            
            updated_template = SmsService.update_template(test_template.id, update_data)
            
            assert updated_template.name == '更新后的模板名称'
            assert '更新后的内容' in updated_template.content
    
    def test_get_all_templates(self, app, test_template):
        with app.app_context():
            templates = SmsService.get_all_templates()
            assert len(templates) >= 1
            
            templates_zh = SmsService.get_all_templates(language='zh')
            assert len(templates_zh) >= 1
            
            templates_en = SmsService.get_all_templates(language='en')
            assert len(templates_en) == 0
    
    def test_get_sms_logs(self, app):
        with app.app_context():
            for i in range(3):
                sms_log = SmsLog(
                    phone=f'1380013800{i}',
                    content=f'测试短信{i}',
                    status='sent' if i % 2 == 0 else 'pending'
                )
                db.session.add(sms_log)
            db.session.commit()
            
            pagination = SmsService.get_sms_logs()
            assert pagination.total >= 3
            
            pagination_sent = SmsService.get_sms_logs(filters={'status': 'sent'})
            assert pagination_sent.total >= 1
