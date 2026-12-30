import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'
TRUE_VALUES = ('1', 'true', 'yes', 'on')

logger = logging.getLogger(__name__)


def load_settings():
    load_dotenv(ENV_FILE)
    return {
        'SECRET_KEY': os.environ.get('SECRET_KEY') or _temporary_secret_key(),
        'SQLALCHEMY_DATABASE_URI': os.environ.get('DATABASE_URL') or 'sqlite:///tasks.db',
        'DEBUG': os.environ.get('FLASK_DEBUG', '').lower() in TRUE_VALUES,
        'HOST': os.environ.get('HOST') or '0.0.0.0',
        'PORT': int(os.environ.get('PORT') or 5000),
    }


def _temporary_secret_key():
    logger.warning('SECRET_KEY não definida: usando uma chave aleatória, válida só neste processo')
    return secrets.token_hex(32)
