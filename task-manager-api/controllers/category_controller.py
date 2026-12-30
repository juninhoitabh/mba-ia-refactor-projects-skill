from flask import jsonify, request

from controllers.validation import creation_fields, require_storable, update_fields
from models.category import DEFAULT_COLOR, Category
from models.errors import InvalidFieldError, ValidationError
from models.task import Task

CATEGORY_FIELDS = ('name', 'description', 'color')


def list_categories():
    task_counts = Task.count_by(Task.category_id)
    return jsonify([
        {**category.to_dict(), 'task_count': task_counts.get(category.id, 0)}
        for category in Category.find_all()
    ])


def create_category():
    data = creation_fields(request.get_json())
    if not data.get('name'):
        raise ValidationError('Nome é obrigatório')

    fields = {
        'name': data['name'],
        'description': data.get('description', ''),
        'color': data.get('color', DEFAULT_COLOR),
    }
    require_storable(fields)
    return jsonify(Category.create(fields).to_dict()), 201


def update_category(category_id):
    category = Category.get_or_fail(category_id)
    fields = update_fields(request.get_json(), CATEGORY_FIELDS)
    if 'name' in fields and fields['name'] is None:
        raise InvalidFieldError('name')
    require_storable(fields)

    category.update(fields)
    return jsonify(category.to_dict())


def delete_category(category_id):
    Category.get_or_fail(category_id).delete()
    return jsonify({'message': 'Categoria deletada'})
