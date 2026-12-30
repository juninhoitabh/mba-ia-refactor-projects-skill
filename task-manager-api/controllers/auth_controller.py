from flask import current_app, jsonify, request
from itsdangerous import URLSafeTimedSerializer

from controllers.validation import creation_fields, require_storable
from models.errors import ValidationError
from models.user import User

TOKEN_SALT = 'auth-token'


def login():
    data = creation_fields(request.get_json())
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    require_storable({'email': email})

    user = User.authenticate(email, password)
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': _issue_token(user.id),
    })


def _issue_token(user_id):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt=TOKEN_SALT)
    return serializer.dumps({'user_id': user_id})
