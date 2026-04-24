from flask import render_template, jsonify
from app.main import main

@main.route('/')
def index():
    return jsonify({
        'message': 'Welcome to Kuaidi SMS Management System',
        'version': '1.0.0',
        'endpoints': {
            'api': '/api',
            'docs': '/api/docs'
        }
    })

@main.route('/health')
def health():
    return jsonify({
        'status': 'healthy',
        'timestamp': None
    }), 200
