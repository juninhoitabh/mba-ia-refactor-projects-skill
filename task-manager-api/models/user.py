import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import db, utc_now
from models.errors import (
    AuthenticationError,
    ConflictError,
    InactiveUserError,
    InvalidFieldError,
    ValidationError,
)
from models.session import commit, find_or_fail

VALID_ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
MIN_PASSWORD_LENGTH = 4

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
LEGACY_MD5_PATTERN = re.compile(r'[0-9a-f]{32}')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    @classmethod
    def find_all(cls):
        return db.session.scalars(db.select(cls)).all()

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(db.select(cls).where(cls.email == email)).first()

    @classmethod
    def get_or_fail(cls, user_id, field='id'):
        return find_or_fail(cls, user_id, 'Usuário não encontrado', field)

    @classmethod
    def ensure_email_available(cls, email, user_id=None):
        existing = cls.find_by_email(email)
        if existing and existing.id != user_id:
            raise ConflictError('Email já cadastrado')

    @classmethod
    def authenticate(cls, email, password):
        user = cls.find_by_email(email)
        if user is None:
            raise AuthenticationError('Credenciais inválidas')
        if not isinstance(password, str):
            raise InvalidFieldError('password')
        if not user.check_password(password):
            raise AuthenticationError('Credenciais inválidas')
        if not user.active:
            raise InactiveUserError('Usuário inativo')
        if user._has_legacy_password() and not user._upgrade_legacy_password(password):
            return cls.authenticate(email, password)
        return user

    @classmethod
    def create(cls, fields):
        user = cls()
        user._assign(fields)
        db.session.add(user)
        commit('Erro ao criar usuário')
        return user

    def update(self, fields):
        self._assign(fields)
        commit('Erro ao atualizar')

    def delete(self):
        """Remove o usuário e as tasks dele na mesma transação."""
        for task in list(self.tasks):
            db.session.delete(task)
        db.session.delete(self)
        commit('Erro ao deletar')

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        if self._has_legacy_password():
            legacy_hash = hashlib.md5(password.encode()).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, password)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def _assign(self, fields):
        for name, value in fields.items():
            if name == 'password':
                self.set_password(value)
            else:
                setattr(self, name, value)

    def _upgrade_legacy_password(self, password):
        """Só grava se a senha ainda for a verificada: uma troca simultânea não pode ser desfeita."""
        result = db.session.execute(
            db.update(User)
            .where(User.id == self.id, User.password == self.password)
            .values(password=generate_password_hash(password))
        )
        commit('Erro interno')
        return result.rowcount == 1

    def _has_legacy_password(self):
        return LEGACY_MD5_PATTERN.fullmatch(self.password) is not None


def validate_email(email):
    if not EMAIL_PATTERN.match(email):
        raise ValidationError('Email inválido')


def validate_password(password, too_short_message):
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(too_short_message)


def validate_role(role):
    if role not in VALID_ROLES:
        raise ValidationError('Role inválido')
