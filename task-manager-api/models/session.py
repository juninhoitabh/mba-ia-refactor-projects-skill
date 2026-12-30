from sqlalchemy.exc import InterfaceError, InvalidRequestError, ProgrammingError

from database import db
from models.errors import InvalidFieldError, NotFoundError, PersistenceError


def find_or_fail(model, record_id, not_found_message, field='id'):
    try:
        record = db.session.get(model, record_id)
    except (InvalidRequestError, InterfaceError, ProgrammingError, OverflowError, TypeError) as error:
        raise InvalidFieldError(field) from error
    if record is None:
        raise NotFoundError(not_found_message)
    return record


def commit(error_message):
    try:
        db.session.commit()
    except Exception as error:
        db.session.rollback()
        raise PersistenceError(error_message) from error
