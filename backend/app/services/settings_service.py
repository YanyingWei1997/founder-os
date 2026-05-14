"""应用设置服务（settings 表 KV 接口）。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select

from app.core.database import session_scope
from app.models import Setting


def get_setting(key: str, default: Any = None) -> Any:
    with session_scope() as s:
        row = s.scalar(select(Setting).where(Setting.key == key))
        if row is None or row.value is None:
            return default
        try:
            return json.loads(row.value)
        except (TypeError, ValueError):
            return row.value


def set_setting(key: str, value: Any) -> None:
    with session_scope() as s:
        row = s.scalar(select(Setting).where(Setting.key == key))
        if row is None:
            s.add(Setting(key=key, value=json.dumps(value, ensure_ascii=False)))
        else:
            row.value = json.dumps(value, ensure_ascii=False)


def list_settings(*, category: str | None = None) -> list[dict]:
    with session_scope() as s:
        stmt = select(Setting).order_by(Setting.category, Setting.key)
        if category:
            stmt = stmt.where(Setting.category == category)
        rows = s.scalars(stmt).all()
        return [
            {
                "key": r.key,
                "value": json.loads(r.value) if r.value else None,
                "label": r.label,
                "category": r.category,
                "value_type": r.value_type,
                "description": r.description,
            }
            for r in rows
        ]


CATEGORY_LABELS = {
    "system": "系统",
    "finance": "财务",
    "reminder": "提醒",
    "voice": "语音识别",
    "customer": "客户",
    "ui": "界面",
    "ai": "AI 能力",
}


def list_settings_grouped() -> list[dict]:
    """按 category 分组返回，前端可直接渲染。"""
    rows = list_settings()
    groups: dict[str, list] = {}
    for r in rows:
        groups.setdefault(r["category"] or "其他", []).append(r)
    result = []
    for cat, items in groups.items():
        result.append({
            "category": cat,
            "category_label": CATEGORY_LABELS.get(cat, cat),
            "items": items,
        })
    # 按预定义顺序排序
    order = list(CATEGORY_LABELS.keys())
    result.sort(key=lambda g: order.index(g["category"]) if g["category"] in order else 99)
    return result
