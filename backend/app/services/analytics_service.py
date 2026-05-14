"""盈利分析服务 — 整合工时 + 财务，计算时薪、日/月利润、成本结构。"""

from __future__ import annotations

from calendar import monthrange
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.database import session_scope
from app.models import Category, Project, TimeEntry, Transaction


def _decimal(val) -> Decimal:
    if val is None:
        return Decimal("0")
    if isinstance(val, Decimal):
        return val
    return Decimal(str(val))


def _hourly_rate(profit: Decimal, minutes: int) -> str:
    if minutes <= 0:
        return "0"
    hours = Decimal(minutes) / Decimal(60)
    return str((profit / hours).quantize(Decimal("0.01")))


def today_kpi() -> dict:
    """今日：工时 / 收入 / 支出 / 净利润 / 时薪。"""
    today = datetime.now().date()
    start = datetime.combine(today, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())

    with session_scope() as s:
        # 工时（含进行中）
        completed_min = s.scalar(
            select(func.coalesce(func.sum(TimeEntry.duration_minutes), 0))
            .where(TimeEntry.start_at >= start, TimeEntry.start_at <= end)
            .where(TimeEntry.end_at.is_not(None))
        ) or 0
        ongoing = s.scalars(
            select(TimeEntry).where(TimeEntry.end_at.is_(None), TimeEntry.start_at >= start)
        ).all()
        ongoing_min = sum(int((datetime.utcnow() - e.start_at).total_seconds() / 60) for e in ongoing)
        total_minutes = int(completed_min) + ongoing_min

        income = _decimal(s.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.type == "income",
                   Transaction.happened_at >= start, Transaction.happened_at <= end)
        ))
        expense = _decimal(s.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.type == "expense",
                   Transaction.happened_at >= start, Transaction.happened_at <= end)
        ))

    profit = income - expense
    return {
        "date": today.isoformat(),
        "total_minutes": total_minutes,
        "total_hours": str((Decimal(total_minutes) / Decimal(60)).quantize(Decimal("0.01"))),
        "income": str(income),
        "expense": str(expense),
        "profit": str(profit),
        "hourly_rate": _hourly_rate(profit, total_minutes),
        "ongoing_timers": len(ongoing),
    }


def monthly_series(months: int = 6) -> dict:
    """近 N 个月：每月收入 / 支出 / 利润 / 工时 / 时薪。"""
    now = datetime.now()
    series = []
    for i in range(months - 1, -1, -1):
        # 找到 i 个月前的月份
        year, month = now.year, now.month - i
        while month <= 0:
            month += 12
            year -= 1
        series.append(_month_kpi(year, month))
    return {"series": series}


def _month_kpi(year: int, month: int) -> dict:
    start = datetime(year, month, 1)
    end = datetime(year, month, monthrange(year, month)[1], 23, 59, 59)

    with session_scope() as s:
        income = _decimal(s.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.type == "income",
                   Transaction.happened_at >= start, Transaction.happened_at <= end)
        ))
        expense = _decimal(s.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0))
            .where(Transaction.type == "expense",
                   Transaction.happened_at >= start, Transaction.happened_at <= end)
        ))
        minutes = int(s.scalar(
            select(func.coalesce(func.sum(TimeEntry.duration_minutes), 0))
            .where(TimeEntry.start_at >= start, TimeEntry.start_at <= end)
            .where(TimeEntry.end_at.is_not(None))
        ) or 0)

    profit = income - expense
    return {
        "year": year,
        "month": month,
        "label": f"{year}-{month:02d}",
        "income": str(income),
        "expense": str(expense),
        "profit": str(profit),
        "minutes": minutes,
        "hourly_rate": _hourly_rate(profit, minutes),
    }


def by_project() -> list[dict]:
    """按项目统计：投入工时 / 项目收入 / 项目支出 / 净利润 / 时薪。"""
    with session_scope() as s:
        # 项目工时
        rows = s.execute(
            select(
                Project.id,
                Project.name,
                Project.code,
                Project.contract_amount,
                func.coalesce(func.sum(TimeEntry.duration_minutes), 0).label("minutes"),
            )
            .outerjoin(TimeEntry, TimeEntry.project_id == Project.id)
            .where(Project.archived.is_(False))
            .group_by(Project.id, Project.name, Project.code, Project.contract_amount)
            .order_by(func.sum(TimeEntry.duration_minutes).desc().nulls_last())
        ).all()

        result = []
        for r in rows:
            # 项目收入 / 支出
            income = _decimal(s.scalar(
                select(func.coalesce(func.sum(Transaction.amount), 0))
                .where(Transaction.type == "income", Transaction.project_id == r.id)
            ))
            expense = _decimal(s.scalar(
                select(func.coalesce(func.sum(Transaction.amount), 0))
                .where(Transaction.type == "expense", Transaction.project_id == r.id)
            ))
            profit = income - expense
            minutes = int(r.minutes or 0)
            result.append({
                "project_id": r.id,
                "name": r.name,
                "code": r.code,
                "contract_amount": str(_decimal(r.contract_amount)),
                "income": str(income),
                "expense": str(expense),
                "profit": str(profit),
                "minutes": minutes,
                "hours": str((Decimal(minutes) / Decimal(60)).quantize(Decimal("0.01"))),
                "hourly_rate": _hourly_rate(profit, minutes),
            })
        return result


def cost_structure(year: int | None = None, month: int | None = None) -> list[dict]:
    """按分类统计本月支出 — 饼图数据。"""
    now = datetime.now()
    year = year or now.year
    month = month or now.month
    start = datetime(year, month, 1)
    end = datetime(year, month, monthrange(year, month)[1], 23, 59, 59)

    with session_scope() as s:
        rows = s.execute(
            select(
                Category.id,
                Category.name,
                Category.deductible,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            )
            .join(Transaction, Transaction.category_id == Category.id)
            .where(Transaction.type == "expense",
                   Transaction.happened_at >= start,
                   Transaction.happened_at <= end)
            .group_by(Category.id, Category.name, Category.deductible)
            .order_by(func.sum(Transaction.amount).desc())
        ).all()

        return [
            {
                "category_id": r.id,
                "name": r.name,
                "deductible": bool(r.deductible),
                "amount": str(_decimal(r.total)),
            }
            for r in rows
        ]
