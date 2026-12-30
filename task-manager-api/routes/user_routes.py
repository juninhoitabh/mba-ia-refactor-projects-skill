from flask import Blueprint

from controllers import auth_controller, user_controller

user_bp = Blueprint('users', __name__)

user_bp.get('/users')(user_controller.list_users)
user_bp.post('/users')(user_controller.create_user)
user_bp.get('/users/<int:user_id>')(user_controller.get_user)
user_bp.put('/users/<int:user_id>')(user_controller.update_user)
user_bp.delete('/users/<int:user_id>')(user_controller.delete_user)
user_bp.get('/users/<int:user_id>/tasks')(user_controller.list_user_tasks)
user_bp.post('/login')(auth_controller.login)
