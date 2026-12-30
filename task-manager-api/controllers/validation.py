from collections.abc import Sized

from models.errors import InvalidFieldError, ValidationError

MAX_DB_INTEGER = 2 ** 63 - 1
MIN_DB_INTEGER = -(2 ** 63)


def require_body(data):
    if not data:
        raise ValidationError('Dados inválidos')
    return data


def creation_fields(data):
    if not isinstance(require_body(data), dict):
        raise ValidationError('Dados inválidos')
    return data


def update_fields(data, known_fields):
    """Campos enviados. Texto ou lista sem campos conhecidos é uma atualização vazia."""
    if isinstance(data, dict):
        return {name: data[name] for name in known_fields if name in data}
    if isinstance(data, (str, list)) and not any(name in data for name in known_fields):
        return {}
    raise ValidationError('Dados inválidos')


def require_type(field, value, expected_type):
    if not isinstance(value, expected_type):
        raise InvalidFieldError(field)


def require_sized(field, value):
    require_type(field, value, Sized)


def require_storable(fields):
    """Recusa valores que o banco não consegue gravar, como listas e objetos."""
    for name, value in fields.items():
        if isinstance(value, (list, dict)) or _exceeds_db_integer(value):
            raise InvalidFieldError(name)


def parse_integer(field, text):
    try:
        number = int(text)
    except ValueError as error:
        raise InvalidFieldError(field) from error
    if _exceeds_db_integer(number):
        raise InvalidFieldError(field)
    return number


def _exceeds_db_integer(value):
    return isinstance(value, int) and not MIN_DB_INTEGER <= value <= MAX_DB_INTEGER
