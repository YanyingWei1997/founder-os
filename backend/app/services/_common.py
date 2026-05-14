"""服务层通用工具：ORM 转 dict、自动编号生成。"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.base import Base


def model_to_dict(obj: Base | None) -> dict | None:
    """将 ORM 对象转为 dict（JS Bridge 可序列化）。"""
    if obj is None:
        return None
    result: dict[str, Any] = {}
    for col in obj.__table__.columns:
        val = getattr(obj, col.name)
        if isinstance(val, Decimal):
            result[col.name] = str(val)
        elif isinstance(val, (datetime, date)):
            result[col.name] = val.isoformat()
        else:
            result[col.name] = val
    return result


def models_to_list(objs) -> list[dict]:
    return [model_to_dict(o) for o in objs]


def next_project_code(session: Session) -> str:
    """生成 P-2026-001 格式编号。"""
    from app.models import Project

    year = datetime.now().year
    prefix = f"P-{year}-"
    existing = session.scalars(
        select(Project.code).where(Project.code.like(f"{prefix}%"))
    ).all()
    max_num = 0
    for code in existing:
        try:
            num = int(code.rsplit("-", 1)[-1])
            max_num = max(max_num, num)
        except ValueError:
            continue
    return f"{prefix}{max_num + 1:03d}"
