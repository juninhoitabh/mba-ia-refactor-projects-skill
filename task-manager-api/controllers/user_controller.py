import logging

from flask import jsonify, request

from controllers.validation import (
    creation_fields,
    require_body,
    require_sized,
    require_storable,
    require_type,
    update_fields,
)
from database import utc_now
from models.errors import InvalidFieldError, ValidationError
from models.task import Task
from models.user import (
    DEFAULT_ROLE,
    MIN_PASSWORD_LENGTH,
    User,
    validate_email,
    validate_password,
    validate_role,
)

USER_FIELDS = ('name', 'email', 'password', 'role', 'active')
USER_TASK_FIELDS = ('id', 'title', 'description', 'status', 'priority', 'created_at', 'due_date')

logger = logging.getLogger(__name__)


def list_users():
    task_counts = Task.count_by(Task.user_id)
    return jsonify([
        {**user.to_dict(), 'task_count': task_counts.get(user.id, 0)}
        for user in User.find_all()
    ])


def get_user(user_id):
    user = User.get_or_fail(user_id)
    tasks = Task.find_by_user(user_id)
    return jsonify({**user.to_dict(), 'tasks': [task.to_dict() for task in tasks]})


def create_user():
    data = creation_fields(request.get_json())
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')

    require_type('email', data['email'], str)
    validate_email(data['email'])
    require_sized('password', data['password'])
    validate_password(
        data['password'], f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres'
    )
    User.ensure_email_available(data['email'])
    role = data.get('role', DEFAULT_ROLE)
    validate_role(role)

    fields = {
        'name': data['name'],
        'email': data['email'],
        'password': data['password'],
        'role': role,
    }
    require_storable(fields)
    user = User.create(fields)
    logger.info('Usuário criado: %s', user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = User.get_or_fail(user_id)
    fields = update_fields(require_body(request.get_json()), USER_FIELDS)

    if 'name' in fields and fields['name'] is None:
        raise InvalidFieldError('name')
    if 'email' in fields:
        require_type('email', fields['email'], str)
        validate_email(fields['email'])
        User.ensure_email_available(fields['email'], user_id)
    if 'password' in fields:
        require_sized('password', fields['password'])
        validate_password(fields['password'], 'Senha muito curta')
    if 'role' in fields:
        validate_role(fields['role'])
    if fields.get('active') not in (None, True, False):
        raise InvalidFieldError('active')
    require_storable(fields)

    user.update(fields)
    return jsonify(user.to_dict())


def delete_user(user_id):
    User.get_or_fail(user_id).delete()
    logger.info('Usuário deletado: %s', user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'})


def list_user_tasks(user_id):
    User.get_or_fail(user_id)
    now = utc_now()
    result = []
    for task in Task.find_by_user(user_id):
        data = task.to_dict()
        result.append({
            **{name: data[name] for name in USER_TASK_FIELDS},
            'overdue': task.is_overdue(now),
        })
    return jsonify(result)
