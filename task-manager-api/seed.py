"""Script para popular o banco com dados iniciais"""
from datetime import timedelta

from app import create_app
from database import db, utc_now
from models.category import Category
from models.task import Task
from models.user import User

USERS = [
    {'name': 'João Silva', 'email': 'joao@email.com', 'password': '1234', 'role': 'admin'},
    {'name': 'Maria Santos', 'email': 'maria@email.com', 'password': 'abcd', 'role': 'user'},
    {'name': 'Pedro Oliveira', 'email': 'pedro@email.com', 'password': 'pass', 'role': 'manager'},
]

CATEGORIES = [
    {'name': 'Backend', 'description': 'Tarefas de backend', 'color': '#3498db'},
    {'name': 'Frontend', 'description': 'Tarefas de frontend', 'color': '#2ecc71'},
    {'name': 'DevOps', 'description': 'Tarefas de infraestrutura', 'color': '#e74c3c'},
    {'name': 'Bug', 'description': 'Correção de bugs', 'color': '#e67e22'},
]

# due_in_days: prazo relativo ao momento da carga
TASKS = [
    {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user': 'João Silva', 'category': 'Backend', 'due_in_days': -3},
    {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user': 'Maria Santos', 'category': 'Frontend', 'due_in_days': 5},
    {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user': 'Pedro Oliveira', 'category': 'DevOps', 'tags': 'devops,ci,github'},
    {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user': 'João Silva', 'category': 'Bug', 'due_in_days': -1},
    {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user': 'João Silva', 'category': 'Backend', 'due_in_days': 10},
    {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user': 'Maria Santos', 'category': 'Backend'},
    {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user': 'Pedro Oliveira', 'category': 'Backend'},
    {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user': 'Maria Santos', 'category': 'Backend', 'tags': 'refactor,tech-debt'},
    {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user': 'Pedro Oliveira', 'category': 'DevOps', 'due_in_days': 20},
    {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user': 'João Silva', 'category': 'Backend', 'tags': 'improvement,validation'},
]


def build_user(data):
    user = User(name=data['name'], email=data['email'], role=data['role'])
    user.set_password(data['password'])
    return user


def build_task(data, user_ids, category_ids, now):
    due_in_days = data.get('due_in_days')
    return Task(
        title=data['title'],
        description=data['description'],
        status=data['status'],
        priority=data['priority'],
        user_id=user_ids[data['user']],
        category_id=category_ids[data['category']],
        due_date=now + timedelta(days=due_in_days) if due_in_days is not None else None,
        tags=data.get('tags'),
    )


def seed_data():
    """Substitui todos os dados em uma única transação: se algo falhar, nada muda."""
    with db.session.begin():
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))

        users = [build_user(data) for data in USERS]
        categories = [Category(**data) for data in CATEGORIES]
        db.session.add_all(users + categories)
        db.session.flush()

        user_ids = {user.name: user.id for user in users}
        category_ids = {category.name: category.id for category in categories}
        now = utc_now()
        db.session.add_all([build_task(data, user_ids, category_ids, now) for data in TASKS])

    print('Seed concluído com sucesso!')
    print(f'  {len(USERS)} usuários')
    print(f'  {len(CATEGORIES)} categorias')
    print(f'  {len(TASKS)} tasks')


if __name__ == '__main__':
    with create_app().app_context():
        seed_data()
