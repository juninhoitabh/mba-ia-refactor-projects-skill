import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.errors import (
    AuthenticationError,
    ConflictError,
    DomainError,
    InactiveUserError,
    NotFoundError,
    PersistenceError,
    ValidationError,
)

STATUS_BY_ERROR = {
    ValidationError: 400,
    AuthenticationError: 401,
    InactiveUserError: 403,
    NotFoundError: 404,
    ConflictError: 409,
    PersistenceError: 500,
}

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    app.register_error_handler(DomainError, handle_domain_error)
    app.register_error_handler(HTTPException, handle_http_error)
    app.register_error_handler(Exception, handle_unexpected_error)


def handle_domain_error(error):
    status = next(code for kind, code in STATUS_BY_ERROR.items() if isinstance(error, kind))
    if status >= 500:
        # Só o tipo da causa: a mensagem do banco traz os valores enviados.
        logger.error('%s (%s)', error, type(error.__cause__).__name__)
    return jsonify({'error': str(error)}), status


def handle_http_error(error):
    return error


def handle_unexpected_error(error):
    logger.exception('Erro não tratado')
    return jsonify({'error': 'Erro interno'}), 500
