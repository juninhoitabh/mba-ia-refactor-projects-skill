from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utc_now():
    """UTC sem fuso, o formato já gravado no banco."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
