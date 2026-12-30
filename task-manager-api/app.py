import logging

from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes.category_routes import category_bp
from routes.report_routes import report_bp
from routes.system_routes import system_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp


def create_app(settings=None):
    app = Flask(__name__)
    app.config.from_mapping(settings or load_settings())

    CORS(app)
    db.init_app(app)
    register_error_handlers(app)

    for blueprint in (system_bp, task_bp, user_bp, category_bp, report_bp):
        app.register_blueprint(blueprint)

    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    application = create_app()
    application.run(host=application.config['HOST'], port=application.config['PORT'])
