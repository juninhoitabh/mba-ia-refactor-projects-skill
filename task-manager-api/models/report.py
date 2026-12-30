from collections import Counter
from datetime import timedelta

from database import utc_now
from models.category import Category
from models.task import DONE_STATUS, VALID_STATUSES, Task, completion_rate
from models.user import User

PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}
HIGH_PRIORITY_LIMIT = 2
RECENT_ACTIVITY_DAYS = 7


def task_statistics():
    by_status = Task.count_by(Task.status)
    total = sum(by_status.values())
    return {
        'total': total,
        **_status_totals(by_status),
        'overdue': len(Task.find_overdue(utc_now())),
        'completion_rate': completion_rate(by_status.get(DONE_STATUS, 0), total),
    }


def general_summary():
    now = utc_now()
    recent_start = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    by_status = Task.count_by(Task.status)
    by_priority = Task.count_by(Task.priority)
    overdue_tasks = Task.find_overdue(now)
    users = User.find_all()

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': sum(by_status.values()),
            'total_users': len(users),
            'total_categories': Category.count(),
        },
        'tasks_by_status': _status_totals(by_status),
        'tasks_by_priority': {
            label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()
        },
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [_overdue_entry(task, now) for task in overdue_tasks],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count(Task.created_at >= recent_start),
            'tasks_completed_last_7_days': Task.count(
                Task.status == DONE_STATUS, Task.updated_at >= recent_start
            ),
        },
        'user_productivity': _user_productivity(users),
    }


def user_statistics(user_id):
    now = utc_now()
    tasks = Task.find_by_user(user_id)
    by_status = Counter(task.status for task in tasks)
    return {
        'total_tasks': len(tasks),
        **_status_totals(by_status),
        'overdue': sum(task.is_overdue(now) for task in tasks),
        'high_priority': sum(task.priority <= HIGH_PRIORITY_LIMIT for task in tasks),
        'completion_rate': completion_rate(by_status[DONE_STATUS], len(tasks)),
    }


def _status_totals(by_status):
    return {status: by_status.get(status, 0) for status in VALID_STATUSES}


def _overdue_entry(task, now):
    return {
        'id': task.id,
        'title': task.title,
        'due_date': str(task.due_date),
        'days_overdue': (now - task.due_date).days,
    }


def _user_productivity(users):
    totals = Task.count_by(Task.user_id)
    completed = Task.count_by(Task.user_id, Task.status == DONE_STATUS)
    return [
        {
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': totals.get(user.id, 0),
            'completed_tasks': completed.get(user.id, 0),
            'completion_rate': completion_rate(completed.get(user.id, 0), totals.get(user.id, 0)),
        }
        for user in users
    ]
