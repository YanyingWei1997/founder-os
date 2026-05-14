"""待办事项服务。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select

from app.core.database import session_scope
from app.models import Todo
from app.services._common import model_to_dict, models_to_list


def list_by_calendar(year: int, month: int) -> dict:
    """按月返回待办：返回 {date_string: [todo_dicts]}。"""
    from calendar import monthrange
    start = datetime(year, month, 1)
    end_day = monthrange(year, month)[1]
    end = datetime(year, month, end_day, 23, 59, 59)

    with session_scope() as s:
        stmt = (
            select(Todo)
            .where(Todo.due_date.is_not(None))
            .where(Todo.due_date >= start, Todo.due_date <= end)
            .order_by(Todo.due_date)
        )
        rows = s.scalars(stmt).all()

    by_day: dict[str, list[dict]] = {}
    for t in rows:
        d = t.due_date.strftime("%Y-%m-%d") if t.due_date else None
        if not d:
            continue
        by_day.setdefault(d, []).append(model_to_dict(t))
    return by_day


def list_upcoming(days: int = 7) -> dict:
    """返回今日 + 未来 N 天的待办（按日期分组）。"""
    from datetime import date, timedelta
    today = date.today()
    end = today + timedelta(days=days)
    start_dt = datetime.combine(today, datetime.min.time())
    end_dt = datetime.combine(end, datetime.max.time())

    with session_scope() as s:
        stmt = (
            select(Todo)
            .where(Todo.status.in_(["pending", "in_progress"]))
            .where(
                # 有 due_date 且在范围内，或无 due_date 但 status pending
                (Todo.due_date.is_(None)) |
                ((Todo.due_date >= start_dt) & (Todo.due_date <= end_dt))
            )
            .order_by(Todo.due_date.is_(None), Todo.due_date)
            .limit(50)
        )
        rows = s.scalars(stmt).all()

    by_day: dict[str, list[dict]] = {"overdue": [], "no_date": []}
    today_str = today.isoformat()

    # 查询逾期
    with session_scope() as s:
        overdue = s.scalars(
            select(Todo)
            .where(Todo.status.in_(["pending", "in_progress"]))
            .where(Todo.due_date.is_not(None))
            .where(Todo.due_date < start_dt)
            .order_by(Todo.due_date.desc())
            .limit(20)
        ).all()
        for t in overdue:
            by_day["overdue"].append(model_to_dict(t))

    for t in rows:
        if t.due_date is None:
            by_day["no_date"].append(model_to_dict(t))
        else:
            key = t.due_date.strftime("%Y-%m-%d")
            by_day.setdefault(key, []).append(model_to_dict(t))

    return by_day


def list_todos(
    *,
    status: str | None = None,
    project_id: int | None = None,
    customer_id: int | None = None,
    energy_level: str | None = None,
    context: str | None = None,
    search: str | None = None,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(Todo).order_by(
            Todo.status,
            Todo.due_date.is_(None),
            Todo.due_date,
            Todo.priority.desc(),
        )
        if status:
            stmt = stmt.where(Todo.status == status)
        if project_id:
            stmt = stmt.where(Todo.project_id == project_id)
        if customer_id:
            stmt = stmt.where(Todo.customer_id == customer_id)
        if energy_level:
            stmt = stmt.where(Todo.energy_level == energy_level)
        if context:
            stmt = stmt.where(Todo.context == context)
        if search:
            stmt = stmt.where(Todo.title.like(f"%{search}%"))
        return models_to_list(s.scalars(stmt).all())


def get_todo(todo_id: int) -> dict | None:
    with session_scope() as s:
        return model_to_dict(s.get(Todo, todo_id))


def create_todo(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        payload = _clean_todo_data(data)
        _parse_datetime_fields(payload)
        t = Todo(**payload)
        s.add(t)
        s.flush()
        return model_to_dict(t)


def update_todo(todo_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        t = s.get(Todo, todo_id)
        if t is None:
            return None
        payload = _clean_todo_data(data)
        _parse_datetime_fields(payload)
        for k, v in payload.items():
            setattr(t, k, v)
        s.flush()
        return model_to_dict(t)


def complete_todo(todo_id: int) -> dict | None:
    with session_scope() as s:
        t = s.get(Todo, todo_id)
        if t is None:
            return None
        t.status = "done"
        t.completed_at = datetime.utcnow()
        s.flush()
        return model_to_dict(t)


def postpone_todo(todo_id: int, new_due_date: str | None = None) -> dict | None:
    with session_scope() as s:
        t = s.get(Todo, todo_id)
        if t is None:
            return None
        t.postponed_count += 1
        if new_due_date:
            t.due_date = datetime.fromisoformat(new_due_date.replace("Z", "+00:00"))
        t.status = "deferred"
        s.flush()
        return model_to_dict(t)


def delete_todo(todo_id: int) -> bool:
    with session_scope() as s:
        t = s.get(Todo, todo_id)
        if t is None:
            return False
        s.delete(t)
        return True


def _clean_todo_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


def _parse_datetime_fields(data: dict[str, Any]) -> None:
    for key in ("start_at", "due_date", "reminder_at", "completed_at"):
        if isinstance(data.get(key), str):
            data[key] = datetime.fromisoformat(data[key].replace("Z", "+00:00"))
