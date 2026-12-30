from flask import jsonify

from models.report import general_summary, user_statistics
from models.user import User


def get_summary():
    return jsonify(general_summary())


def get_user_report(user_id):
    user = User.get_or_fail(user_id)
    return jsonify({
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': user_statistics(user_id),
    })
