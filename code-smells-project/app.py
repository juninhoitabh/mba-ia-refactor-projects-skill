import logging

from flask import Flask
from flask_cors import CORS

from config.settings import load_settings
from database.connection import close_db, get_db
from database.password_migration import hash_legacy_passwords
from database.schema import create_schema
from database.seed import seed_if_empty
from middlewares.error_handler import register_error_handlers
from views.routes import register_routes


def create_app(settings=None):
    app = Flask(__name__)
    app.config.from_mapping(settings or load_settings())
    CORS(app)
    app.teardown_appcontext(close_db)
    register_routes(app)
    register_error_handlers(app)

    with app.app_context():
        create_schema(get_db())
        hash_legacy_passwords(get_db())
        seed_if_empty(get_db())
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = create_app()
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=app.config["DEBUG"])
