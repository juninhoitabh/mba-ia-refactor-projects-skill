"""Change a password, from another connection, right after a legacy login has verified the old one.

Run from task-manager-api. It creates and removes its own database: DATABASE_URL and .env are not used.
"""
import hashlib
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

sys.path.insert(0, "")
from app import create_app
from database import db
from models.user import User
from werkzeug.security import generate_password_hash

EMAIL = "ana@example.com"


def set_password(path, stored):
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("UPDATE users SET password = ? WHERE email = ?", (stored, EMAIL))


def run(path):
    app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}", "SECRET_KEY": "key used only in this check"})
    with app.app_context():
        db.session.add(User(name="Ana", email=EMAIL, password=hashlib.md5(b"old1").hexdigest()))
        db.session.commit()

    verify = User.check_password

    def verify_then_change(user, password):
        verified = verify(user, password)
        User.check_password = verify
        set_password(path, generate_password_hash("new1"))
        return verified

    User.check_password = verify_then_change
    client = app.test_client()
    statuses = [client.post("/login", json={"email": EMAIL, "password": password}).status_code
                for password in ("old1", "old1", "new1")]
    with app.app_context():
        db.engine.dispose()
    return statuses


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(run(Path(folder) / "race.db"))
