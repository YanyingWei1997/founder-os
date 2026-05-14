"""工具与资源服务（网址 / Skill / Snippet）。"""

from __future__ import annotations

import webbrowser
from datetime import datetime
from typing import Any

from sqlalchemy import select

from app.core.database import session_scope
from app.models import Asset
from app.services._common import model_to_dict, models_to_list


ASSET_CATEGORIES = [
    {"key": "ai", "label": "AI 工具", "icon": "🤖", "color": "#8b5cf6"},
    {"key": "writing", "label": "写作工具", "icon": "✍️", "color": "#fcc40e"},
    {"key": "research", "label": "搜索研究", "icon": "🔍", "color": "#3b82f6"},
    {"key": "productivity", "label": "效率工具", "icon": "⚡", "color": "#10b981"},
    {"key": "design", "label": "设计资源", "icon": "🎨", "color": "#ec4899"},
    {"key": "workflow", "label": "工作流方法", "icon": "🛠", "color": "#f97316"},
    {"key": "template", "label": "模板片段", "icon": "📝", "color": "#06b6d4"},
    {"key": "other", "label": "其他", "icon": "📌", "color": "#6b7280"},
]


def list_assets(
    *,
    type_: str | None = None,
    category: str | None = None,
    favorite_only: bool = False,
    search: str | None = None,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(Asset).order_by(
            Asset.is_favorite.desc(),
            Asset.usage_count.desc(),
            Asset.updated_at.desc(),
        )
        if type_:
            stmt = stmt.where(Asset.type == type_)
        if category:
            stmt = stmt.where(Asset.category == category)
        if favorite_only:
            stmt = stmt.where(Asset.is_favorite.is_(True))
        if search:
            like = f"%{search}%"
            stmt = stmt.where(Asset.title.like(like) | Asset.description.like(like))
        return models_to_list(s.scalars(stmt).all())


def get_asset(asset_id: int) -> dict | None:
    with session_scope() as s:
        return model_to_dict(s.get(Asset, asset_id))


def create_asset(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        a = Asset(**_clean(data))
        s.add(a)
        s.flush()
        return model_to_dict(a)


def update_asset(asset_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        a = s.get(Asset, asset_id)
        if a is None:
            return None
        for k, v in _clean(data).items():
            setattr(a, k, v)
        s.flush()
        return model_to_dict(a)


def delete_asset(asset_id: int) -> bool:
    with session_scope() as s:
        a = s.get(Asset, asset_id)
        if a is None:
            return False
        s.delete(a)
        return True


def toggle_favorite(asset_id: int) -> dict | None:
    with session_scope() as s:
        a = s.get(Asset, asset_id)
        if a is None:
            return None
        a.is_favorite = not a.is_favorite
        return model_to_dict(a)


def touch(asset_id: int) -> dict | None:
    """记录使用次数 + 最近访问时间。"""
    with session_scope() as s:
        a = s.get(Asset, asset_id)
        if a is None:
            return None
        a.usage_count += 1
        a.last_used_at = datetime.utcnow()
        return model_to_dict(a)


def open_url(url: str) -> dict:
    """在系统默认浏览器打开 URL。"""
    if not url:
        return {"ok": False, "message": "URL 为空"}
    webbrowser.open(url)
    return {"ok": True}


def get_categories() -> list[dict]:
    return ASSET_CATEGORIES


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at", "usage_count", "last_used_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}
