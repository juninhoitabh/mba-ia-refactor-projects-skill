import logging
from datetime import datetime

from flask import jsonify, request

from controllers.validation import (
    creation_fields,
    parse_integer,
    require_body,
    require_sized,
    require_storable,
    require_type,
    update_fields,
)
from database import utc_now
from models.category import Category
from models.errors import InvalidFieldError, ValidationError
from models.report import task_statistics
from models.task import (
    DEFAULT_PRIORITY,
    DEFAULT_STATUS,
    Task,
    validate_priority,
    validate_status,
    validate_title,
)
from models.user import User

DATE_FORMAT = '%Y-%m-%d'
TASK_FIELDS = (
    'title', 'description', 'status', 'priority', 'user_id', 'category_id', 'due_date', 'tags',
)

logger = logging.getLogger(__name__)


def list_tasks():
    now = utc_now()
    return jsonify([
        {
            **task.to_dict(),
            'overdue': task.is_overdue(now),
            'user_name': task.user.name if task.user else None,
            'category_name': task.category.name if task.category else None,
        }
        for task in Task.find_all_with_relations()
    ])


def get_task(task_id):
    task = Task.get_or_fail(task_id)
    return jsonify({**task.to_dict(), 'overdue': task.is_overdue(utc_now())})


def create_task():
    data = creation_fields(request.get_json())
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')

    fields = _parse_fields(
        {
            'title': data['title'],
            'description': data.get('description', ''),
            'status': data.get('status', DEFAULT_STATUS),
            'priority': data.get('priority', DEFAULT_PRIORITY),
            'user_id': data.get('user_id'),
            'category_id': data.get('category_id'),
            'due_date': data.get('due_date'),
            'tags': data.get('tags') or None,
        },
        invalid_date_message='Formato de data inválido. Use YYYY-MM-DD',
    )
    task = Task.create(fields)
    logger.info('Task criada: %s', task.id)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = Task.get_or_fail(task_id)
    data = update_fields(require_body(request.get_json()), TASK_FIELDS)
    task.update(_parse_fields(data, invalid_date_message='Formato de data inválido'))
    logger.info('Task atualizada: %s', task.id)
    return jsonify(task.to_dict())


def delete_task(task_id):
    Task.get_or_fail(task_id).delete()
    logger.info('Task deletada: %s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'})


def search_tasks():
    priority = request.args.get('priority')
    user_id = request.args.get('user_id')
    tasks = Task.search(
        text=request.args.get('q'),
        status=request.args.get('status'),
        priority=parse_integer('priority', priority) if priority else None,
        user_id=parse_integer('user_id', user_id) if user_id else None,
    )
    return jsonify([task.to_dict() for task in tasks])


def get_task_stats():
    return jsonify(task_statistics())


def _parse_fields(data, invalid_date_message):
    """Valida os campos presentes. A ordem define qual erro o cliente vê primeiro."""
    fields = dict(data)
    if 'title' in fields:
        require_sized('title', fields['title'])
        validate_title(fields['title'])
    if 'status' in fields:
        validate_status(fields['status'])
    if 'priority' in fields:
        require_type('priority', fields['priority'], (int, float))
        validate_priority(fields['priority'])
    if fields.get('user_id'):
        User.get_or_fail(fields['user_id'], field='user_id')
    if fields.get('category_id'):
        Category.get_or_fail(fields['category_id'], field='category_id')
    if 'due_date' in fields:
        fields['due_date'] = _parse_due_date(fields['due_date'], invalid_date_message)
    if isinstance(fields.get('tags'), list):
        fields['tags'] = _join_tags(fields['tags'])
    require_storable(fields)
    return fields


def _parse_due_date(value, invalid_date_message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError) as error:
        raise ValidationError(invalid_date_message) from error


def _join_tags(tags):
    if not all(isinstance(tag, str) for tag in tags):
        raise InvalidFieldError('tags')
    return ','.join(tags)
