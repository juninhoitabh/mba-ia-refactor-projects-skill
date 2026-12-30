from database import db, utc_now
from models.errors import ValidationError
from models.session import commit, find_or_fail

VALID_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
DEFAULT_STATUS = 'pending'
DONE_STATUS = 'done'
CLOSED_STATUSES = (DONE_STATUS, 'cancelled')

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    @classmethod
    def find_all_with_relations(cls):
        query = db.select(cls).options(db.joinedload(cls.user), db.joinedload(cls.category))
        return db.session.scalars(query).all()

    @classmethod
    def find_by_user(cls, user_id):
        return db.session.scalars(db.select(cls).where(cls.user_id == user_id)).all()

    @classmethod
    def find_overdue(cls, now):
        past_due = db.session.scalars(db.select(cls).where(cls.due_date < now))
        return [task for task in past_due if task.is_overdue(now)]

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        query = db.select(cls)
        if text:
            pattern = f'%{text}%'
            query = query.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query).all()

    @classmethod
    def count(cls, *conditions):
        return db.session.scalar(db.select(db.func.count(cls.id)).where(*conditions))

    @classmethod
    def count_by(cls, column, *conditions):
        """Quantidade de tasks por valor da coluna; valores sem tasks não aparecem."""
        query = db.select(column, db.func.count(cls.id)).where(*conditions).group_by(column)
        return {value: total for value, total in db.session.execute(query)}

    @classmethod
    def get_or_fail(cls, task_id):
        return find_or_fail(cls, task_id, 'Task não encontrada')

    @classmethod
    def create(cls, fields):
        task = cls(**fields)
        db.session.add(task)
        commit('Erro ao criar task')
        return task

    def update(self, fields):
        for name, value in fields.items():
            setattr(self, name, value)
        self.updated_at = utc_now()
        commit('Erro ao atualizar')

    def delete(self):
        db.session.delete(self)
        commit('Erro ao deletar')

    def is_overdue(self, now):
        return bool(self.due_date and self.due_date < now and self.status not in CLOSED_STATUSES)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }


def validate_title(title):
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')


def validate_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')


def validate_priority(priority):
    if priority < MIN_PRIORITY or priority > MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')


def completion_rate(completed, total):
    return round((completed / total) * 100, 2) if total > 0 else 0
