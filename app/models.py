from datetime import datetime
from app import db
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=True)
    password_hash = db.Column(db.String(128))
    user_type = db.Column(db.String(20), nullable=False, default='customer')  # customer, courier, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'phone': self.phone,
            'name': self.name,
            'user_type': self.user_type,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(50), unique=True, nullable=False)
    
    sender_name = db.Column(db.String(100), nullable=False)
    sender_phone = db.Column(db.String(20), nullable=False)
    sender_address = db.Column(db.String(500), nullable=False)
    
    receiver_name = db.Column(db.String(100), nullable=False)
    receiver_phone = db.Column(db.String(20), nullable=False)
    receiver_address = db.Column(db.String(500), nullable=False)
    
    package_type = db.Column(db.String(50), nullable=True)
    package_weight = db.Column(db.Float, nullable=True)
    package_size = db.Column(db.String(100), nullable=True)
    
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, picked, in_transit, delivered, cancelled
    courier_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    courier = db.relationship('User', backref='orders', foreign_keys=[courier_id])
    status_history = db.relationship('OrderStatusHistory', backref='order', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_no': self.order_no,
            'sender_name': self.sender_name,
            'sender_phone': self.sender_phone,
            'sender_address': self.sender_address,
            'receiver_name': self.receiver_name,
            'receiver_phone': self.receiver_phone,
            'receiver_address': self.receiver_address,
            'package_type': self.package_type,
            'package_weight': self.package_weight,
            'package_size': self.package_size,
            'status': self.status,
            'courier_id': self.courier_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class OrderStatusHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    description = db.Column(db.String(500), nullable=True)
    location = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'status': self.status,
            'description': self.description,
            'location': self.location,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SmsTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    template_code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    language = db.Column(db.String(10), nullable=False, default='zh')
    subject = db.Column(db.String(200), nullable=True)
    content = db.Column(db.Text, nullable=False)
    variables = db.Column(db.Text, nullable=True)  # JSON string of variable names
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'template_code': self.template_code,
            'name': self.name,
            'language': self.language,
            'subject': self.subject,
            'content': self.content,
            'variables': self.variables,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SmsLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=True)
    phone = db.Column(db.String(20), nullable=False)
    template_code = db.Column(db.String(50), nullable=True)
    content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(10), nullable=True, default='zh')
    status = db.Column(db.String(20), nullable=False, default='pending')  # pending, sent, failed
    gateway_response = db.Column(db.Text, nullable=True)
    sent_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    order = db.relationship('Order', backref='sms_logs')
    
    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'phone': self.phone,
            'template_code': self.template_code,
            'content': self.content,
            'language': self.language,
            'status': self.status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
