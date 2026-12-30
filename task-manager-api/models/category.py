from database import db, utc_now
from models.session import commit, find_or_fail

DEFAULT_COLOR = '#000000'


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utc_now)

    @classmethod
    def find_all(cls):
        return db.session.scalars(db.select(cls)).all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count(cls.id)))

    @classmethod
    def get_or_fail(cls, category_id, field='id'):
        return find_or_fail(cls, category_id, 'Categoria não encontrada', field)

    @classmethod
    def create(cls, fields):
        category = cls(**fields)
        db.session.add(category)
        commit('Erro ao criar categoria')
        return category

    def update(self, fields):
        for name, value in fields.items():
            setattr(self, name, value)
        commit('Erro ao atualizar')

    def delete(self):
        db.session.delete(self)
        commit('Erro ao deletar')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }
