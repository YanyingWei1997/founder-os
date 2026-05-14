"""打卡 / 工时服务。"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select

from app.core.database import session_scope
from app.models import TimeEntry
from app.services._common import model_to_dict, models_to_list


TASK_TYPE_LABELS = {
    "client_work": "客户工作",
    "internal": "内部建设",
    "learning": "学习成长",
    "sales": "销售获客",
    "admin": "行政事务",
    "break": "休息",
}


def get_active_timer() -> dict | None:
    """返回当前正在进行中的打卡（end_at IS NULL），没有则 None。"""
    with session_scope() as s:
        stmt = (
            select(TimeEntry)
            .where(TimeEntry.end_at.is_(None))
            .order_by(TimeEntry.start_at.desc())
            .limit(1)
        )
        entry = s.scalars(stmt).first()
        return model_to_dict(entry)


def start_timer(data: dict[str, Any]) -> dict:
    """开始一次打卡。如果已有正在进行的会被先结束。"""
    now = datetime.utcnow()
    with session_scope() as s:
        # 先结束已有的
        ongoing = s.scalars(
            select(TimeEntry).where(TimeEntry.end_at.is_(None))
        ).all()
        for e in ongoing:
            e.end_at = now
            duration = (e.end_at - e.start_at).total_seconds() / 60
            e.duration_minutes = max(0, int(duration))

        # 创建新条目
        entry = TimeEntry(
            start_at=now,
            project_id=data.get("project_id") or None,
            customer_id=data.get("customer_id") or None,
            task_type=data.get("task_type") or "client_work",
            notes=data.get("notes") or None,
            source="timer",
        )
        s.add(entry)
        s.flush()
        return model_to_dict(entry)


def stop_timer(entry_id: int | None = None) -> dict | None:
    """结束指定计时器；不指定则结束所有进行中。"""
    now = datetime.utcnow()
    with session_scope() as s:
        if entry_id is not None:
            entry = s.get(TimeEntry, entry_id)
            if entry is None or entry.end_at is not None:
                return None
            entry.end_at = now
            entry.duration_minutes = max(0, int((now - entry.start_at).total_seconds() / 60))
            s.flush()
            return model_to_dict(entry)

        # 结束所有进行中
        ongoing = s.scalars(select(TimeEntry).where(TimeEntry.end_at.is_(None))).all()
        result = None
        for e in ongoing:
            e.end_at = now
            e.duration_minutes = max(0, int((now - e.start_at).total_seconds() / 60))
            result = model_to_dict(e)
        return result


def manual_add(data: dict[str, Any]) -> dict:
    """手动补录工时条目。"""
    start = _parse_dt(data.get("start_at"))
    end = _parse_dt(data.get("end_at"))
    if start is None:
        raise ValueError("start_at 必填")
    duration = None
    if end:
        duration = max(0, int((end - start).total_seconds() / 60))

    with session_scope() as s:
        entry = TimeEntry(
            start_at=start,
            end_at=end,
            duration_minutes=duration,
            project_id=data.get("project_id") or None,
            customer_id=data.get("customer_id") or None,
            task_type=data.get("task_type") or "client_work",
            notes=data.get("notes") or None,
            source="manual",
        )
        s.add(entry)
        s.flush()
        return model_to_dict(entry)


def update_entry(entry_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        entry = s.get(TimeEntry, entry_id)
        if entry is None:
            return None
        if "start_at" in data and data["start_at"]:
            entry.start_at = _parse_dt(data["start_at"])
        if "end_at" in data:
            entry.end_at = _parse_dt(data["end_at"]) if data["end_at"] else None
        if "project_id" in data:
            entry.project_id = data["project_id"] or None
        if "customer_id" in data:
            entry.customer_id = data["customer_id"] or None
        if "task_type" in data and data["task_type"]:
            entry.task_type = data["task_type"]
        if "notes" in data:
            entry.notes = data["notes"]
        # 重算 duration
        if entry.start_at and entry.end_at:
            entry.duration_minutes = max(0, int((entry.end_at - entry.start_at).total_seconds() / 60))
        elif entry.end_at is None:
            entry.duration_minutes = None
        s.flush()
        return model_to_dict(entry)


def delete_entry(entry_id: int) -> bool:
    with session_scope() as s:
        entry = s.get(TimeEntry, entry_id)
        if entry is None:
            return False
        s.delete(entry)
        return True


def list_entries(
    *,
    project_id: int | None = None,
    customer_id: int | None = None,
    task_type: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 200,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(TimeEntry).order_by(TimeEntry.start_at.desc()).limit(limit)
        if project_id:
            stmt = stmt.where(TimeEntry.project_id == project_id)
        if customer_id:
            stmt = stmt.where(TimeEntry.customer_id == customer_id)
        if task_type:
            stmt = stmt.where(TimeEntry.task_type == task_type)
        if date_from:
            stmt = stmt.where(TimeEntry.start_at >= _parse_dt(date_from))
        if date_to:
            stmt = stmt.where(TimeEntry.start_at <= _parse_dt(date_to))
        return models_to_list(s.scalars(stmt).all())


def summary_today() -> dict:
    """今日工时汇总。"""
    today = datetime.now().date()
    start = datetime.combine(today, datetime.min.time())
    end = datetime.combine(today, datetime.max.time())

    with session_scope() as s:
        total = s.scalar(
            select(func.coalesce(func.sum(TimeEntry.duration_minutes), 0))
            .where(TimeEntry.start_at >= start, TimeEntry.start_at <= end)
            .where(TimeEntry.end_at.is_not(None))
        )
        # 加上正在进行的（按到现在为止）
        ongoing = s.scalars(
            select(TimeEntry).where(TimeEntry.end_at.is_(None), TimeEntry.start_at >= start)
        ).all()
        for e in ongoing:
            total = (total or 0) + int((datetime.utcnow() - e.start_at).total_seconds() / 60)
        return {
            "date": today.isoformat(),
            "total_minutes": total or 0,
            "ongoing_count": len(ongoing),
        }


def summary_by_task_type(date_from: str | None = None, date_to: str | None = None) -> list[dict]:
    """按 task_type 统计工时。"""
    with session_scope() as s:
        stmt = (
            select(
                TimeEntry.task_type,
                func.coalesce(func.sum(TimeEntry.duration_minutes), 0).label("total_minutes"),
            )
            .where(TimeEntry.end_at.is_not(None))
            .group_by(TimeEntry.task_type)
        )
        if date_from:
            stmt = stmt.where(TimeEntry.start_at >= _parse_dt(date_from))
        if date_to:
            stmt = stmt.where(TimeEntry.start_at <= _parse_dt(date_to))
        rows = s.execute(stmt).all()
        return [
            {
                "task_type": r.task_type or "unknown",
                "label": TASK_TYPE_LABELS.get(r.task_type, r.task_type or "未分类"),
                "minutes": int(r.total_minutes or 0),
            }
            for r in rows
        ]


def _parse_dt(s: Any) -> datetime | None:
    if not s:
        return None
    if isinstance(s, datetime):
        return s
    if isinstance(s, str):
        return datetime.fromisoformat(s.replace("Z", "+00:00").replace("T", " ").replace(" ", "T", 1))
    return None
