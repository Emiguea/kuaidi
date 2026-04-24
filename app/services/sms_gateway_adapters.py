import abc
import json
import requests
from datetime import datetime
from flask import current_app

class BaseSmsAdapter(abc.ABC):
    @abc.abstractmethod
    def send_sms(self, phone, content, **kwargs):
        pass
    
    @abc.abstractmethod
    def get_status(self, message_id):
        pass
    
    @abc.abstractmethod
    def get_balance(self):
        pass

class DefaultSmsAdapter(BaseSmsAdapter):
    def __init__(self):
        self.gateway_url = current_app.config.get('SMS_GATEWAY_URL')
        self.api_key = current_app.config.get('SMS_GATEWAY_API_KEY')
    
    def send_sms(self, phone, content, **kwargs):
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }
        
        payload = {
            'phone': phone,
            'content': content,
            'timestamp': datetime.utcnow().isoformat(),
            **kwargs
        }
        
        try:
            response = requests.post(self.gateway_url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            return True, response.json()
        except requests.exceptions.RequestException as e:
            return False, {'error': str(e)}
    
    def get_status(self, message_id):
        try:
            url = f"{self.gateway_url}/status/{message_id}"
            headers = {'Authorization': f'Bearer {self.api_key}'}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            return True, response.json()
        except requests.exceptions.RequestException as e:
            return False, {'error': str(e)}
    
    def get_balance(self):
        try:
            url = f"{self.gateway_url}/balance"
            headers = {'Authorization': f'Bearer {self.api_key}'}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            return True, response.json()
        except requests.exceptions.RequestException as e:
            return False, {'error': str(e)}

class AliyunSmsAdapter(BaseSmsAdapter):
    def __init__(self, access_key_id, access_key_secret, sign_name, template_code=None):
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.sign_name = sign_name
        self.template_code = template_code
        self.gateway_url = 'https://dysmsapi.aliyuncs.com'
    
    def send_sms(self, phone, content, template_code=None, template_param=None, **kwargs):
        import hashlib
        import hmac
        import uuid
        from urllib.parse import quote_plus
        
        def sign(secret, params):
            sorted_params = sorted(params.items(), key=lambda x: x[0])
            query_string = '&'.join([f'{quote_plus(k)}={quote_plus(v)}' for k, v in sorted_params])
            string_to_sign = f'POST&{quote_plus("/")}&{quote_plus(query_string)}'
            signature = hmac.new(
                f'{secret}&'.encode('utf-8'),
                string_to_sign.encode('utf-8'),
                hashlib.sha1
            ).digest()
            import base64
            return base64.b64encode(signature).decode('utf-8')
        
        params = {
            'AccessKeyId': self.access_key_id,
            'Action': 'SendSms',
            'Format': 'JSON',
            'PhoneNumbers': phone,
            'RegionId': 'cn-hangzhou',
            'SignName': self.sign_name,
            'SignatureMethod': 'HMAC-SHA1',
            'SignatureNonce': str(uuid.uuid4()),
            'SignatureVersion': '1.0',
            'TemplateCode': template_code or self.template_code,
            'Timestamp': datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
            'Version': '2017-05-25'
        }
        
        if template_param:
            params['TemplateParam'] = json.dumps(template_param, ensure_ascii=False)
        
        signature = sign(self.access_key_secret, params)
        params['Signature'] = signature
        
        try:
            response = requests.post(self.gateway_url, data=params, timeout=10)
            result = response.json()
            
            if result.get('Code') == 'OK':
                return True, result
            else:
                return False, result
        except requests.exceptions.RequestException as e:
            return False, {'error': str(e)}
    
    def get_status(self, message_id):
        return False, {'error': 'Not implemented for Aliyun'}
    
    def get_balance(self):
        return False, {'error': 'Not implemented for Aliyun'}

class TencentSmsAdapter(BaseSmsAdapter):
    def __init__(self, secret_id, secret_key, sdk_app_id, sign_name):
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.sdk_app_id = sdk_app_id
        self.sign_name = sign_name
        self.gateway_url = 'https://sms.tencentcloudapi.com'
    
    def send_sms(self, phone, content, template_id=None, template_param=None, **kwargs):
        import hashlib
        import hmac
        import time
        import uuid
        
        def sign_tencent(secret_key, secret_id, service, action, payload):
            algorithm = "TC3-HMAC-SHA256"
            timestamp = int(time.time())
            date = datetime.utcfromtimestamp(timestamp).strftime("%Y-%m-%d")
            
            http_request_method = "POST"
            canonical_uri = "/"
            canonical_querystring = ""
            ct = "application/json; charset=utf-8"
            payload_json = json.dumps(payload)
            
            canonical_headers = f"content-type:{ct}\nhost:sms.tencentcloudapi.com\n"
            signed_headers = "content-type;host"
            hashed_request_payload = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
            
            canonical_request = f"{http_request_method}\n{canonical_uri}\n{canonical_querystring}\n{canonical_headers}\n{signed_headers}\n{hashed_request_payload}"
            
            credential_scope = f"{date}/sms/tc3_request"
            hashed_canonical_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
            string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical_request}"
            
            def sign_key(secret_key, date):
                return hmac.new(("TC3" + secret_key).encode("utf-8"), date.encode("utf-8"), hashlib.sha256).digest()
            
            def sign_string(key, msg):
                return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()
            
            secret_date = sign_key(secret_key, date)
            secret_service = sign_string(secret_date, "sms")
            secret_signing = sign_string(secret_service, "tc3_request")
            signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
            
            authorization = f"{algorithm} Credential={secret_id}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"
            
            return authorization, timestamp
        
        payload = {
            'PhoneNumberSet': [phone],
            'SmsSdkAppId': self.sdk_app_id,
            'SignName': self.sign_name,
            'TemplateId': template_id
        }
        
        if template_param:
            payload['TemplateParamSet'] = template_param if isinstance(template_param, list) else [str(template_param)]
        
        authorization, timestamp = sign_tencent(
            self.secret_key, self.secret_id, 'sms', 'SendSms', payload
        )
        
        headers = {
            'Authorization': authorization,
            'Content-Type': 'application/json; charset=utf-8',
            'Host': 'sms.tencentcloudapi.com',
            'X-TC-Action': 'SendSms',
            'X-TC-Timestamp': str(timestamp),
            'X-TC-Version': '2021-01-11',
            'X-TC-Region': 'ap-guangzhou'
        }
        
        try:
            response = requests.post(self.gateway_url, json=payload, headers=headers, timeout=10)
            result = response.json()
            
            if result.get('Response', {}).get('SendStatusSet', [{}])[0].get('Code') == 'Ok':
                return True, result
            else:
                return False, result
        except requests.exceptions.RequestException as e:
            return False, {'error': str(e)}
    
    def get_status(self, message_id):
        return False, {'error': 'Not implemented for Tencent'}
    
    def get_balance(self):
        return False, {'error': 'Not implemented for Tencent'}

class SmsAdapterFactory:
    _adapters = {
        'default': DefaultSmsAdapter,
        'aliyun': AliyunSmsAdapter,
        'tencent': TencentSmsAdapter
    }
    
    @classmethod
    def get_adapter(cls, adapter_type='default', **kwargs):
        adapter_class = cls._adapters.get(adapter_type.lower())
        if not adapter_class:
            raise ValueError(f'Unknown adapter type: {adapter_type}')
        
        return adapter_class(**kwargs)
    
    @classmethod
    def register_adapter(cls, name, adapter_class):
        if not issubclass(adapter_class, BaseSmsAdapter):
            raise ValueError('Adapter must inherit from BaseSmsAdapter')
        cls._adapters[name.lower()] = adapter_class
