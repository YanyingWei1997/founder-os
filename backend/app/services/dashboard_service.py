"""仪表盘统计服务。"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.core.database import session_scope
from app.models import Customer, Project, Todo
from app.services.finance_service import get_monthly_summary


def get_dashboard_stats() -> dict:
    today = datetime.now().date()
    today_end = datetime.combine(today, datetime.max.time())
    today_start = datetime.combine(today, datetime.min.time())

    with session_scope() as s:
        active_projects = s.scalar(
            select(func.count(Project.id)).where(
                Project.status == "active", Project.archived.is_(False)
            )
        )
        total_customers = s.scalar(
            select(func.count(Customer.id)).where(Customer.archived.is_(False))
        )
        pending_todos = s.scalar(
            select(func.count(Todo.id)).where(
                Todo.status.in_(["pending", "in_progress"])
            )
        )
        today_due = s.scalar(
            select(func.count(Todo.id)).where(
                Todo.status.in_(["pending", "in_progress"]),
                Todo.due_date >= today_start,
                Todo.due_date <= today_end,
            )
        )
        overdue_todos = s.scalar(
            select(func.count(Todo.id)).where(
                Todo.status.in_(["pending", "in_progress"]),
                Todo.due_date < today_start,
            )
        )

    now = datetime.now()
    summary = get_monthly_summary(now.year, now.month)

    return {
        "active_projects": active_projects or 0,
        "total_customers": total_customers or 0,
        "pending_todos": pending_todos or 0,
        "today_due_todos": today_due or 0,
        "overdue_todos": overdue_todos or 0,
        "month_income": summary["income"],
        "month_expense": summary["expense"],
        "month_profit": summary["profit"],
        "receivable_pending": summary["receivable_pending"],
    }
