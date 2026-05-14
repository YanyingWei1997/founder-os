"""提示词知识库服务。"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy import func, select

from app.core.database import session_scope
from app.models import Prompt
from app.services._common import model_to_dict, models_to_list


# 提取 {变量名} 形式的占位符
_VAR_PATTERN = re.compile(r"\{([一-龥\w]+)\}")


PROMPT_CATEGORIES = [
    {"key": "writing", "label": "写作改稿", "icon": "✍️", "color": "#fcc40e"},
    {"key": "review", "label": "审阅评估", "icon": "🔍", "color": "#10b981"},
    {"key": "client", "label": "客户沟通", "icon": "💬", "color": "#f97316"},
    {"key": "finance", "label": "财务", "icon": "💰", "color": "#06b6d4"},
    {"key": "learning", "label": "学习成长", "icon": "📚", "color": "#a855f7"},
    {"key": "research", "label": "研究分析", "icon": "🔬", "color": "#3b82f6"},
    {"key": "ideation", "label": "创意构思", "icon": "💡", "color": "#ec4899"},
    {"key": "other", "label": "其他", "icon": "📌", "color": "#6b7280"},
]


def _extract_variables(content: str) -> list[str]:
    found = _VAR_PATTERN.findall(content or "")
    seen = []
    for v in found:
        if v not in seen:
            seen.append(v)
    return seen


def list_prompts(
    *,
    category: str | None = None,
    favorite_only: bool = False,
    search: str | None = None,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(Prompt).order_by(
            Prompt.is_favorite.desc(),
            Prompt.usage_count.desc(),
            Prompt.updated_at.desc(),
        )
        if category:
            stmt = stmt.where(Prompt.category == category)
        if favorite_only:
            stmt = stmt.where(Prompt.is_favorite.is_(True))
        if search:
            like = f"%{search}%"
            stmt = stmt.where(Prompt.title.like(like) | Prompt.content.like(like))
        return models_to_list(s.scalars(stmt).all())


def get_prompt(prompt_id: int) -> dict | None:
    with session_scope() as s:
        return model_to_dict(s.get(Prompt, prompt_id))


def create_prompt(data: dict[str, Any]) -> dict:
    payload = _clean(data)
    payload["variables"] = _extract_variables(payload.get("content", ""))
    with session_scope() as s:
        p = Prompt(**payload)
        s.add(p)
        s.flush()
        return model_to_dict(p)


def update_prompt(prompt_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        p = s.get(Prompt, prompt_id)
        if p is None:
            return None
        payload = _clean(data)
        if "content" in payload:
            payload["variables"] = _extract_variables(payload["content"])
        for k, v in payload.items():
            setattr(p, k, v)
        s.flush()
        return model_to_dict(p)


def delete_prompt(prompt_id: int) -> bool:
    with session_scope() as s:
        p = s.get(Prompt, prompt_id)
        if p is None:
            return False
        s.delete(p)
        return True


def toggle_favorite(prompt_id: int) -> dict | None:
    with session_scope() as s:
        p = s.get(Prompt, prompt_id)
        if p is None:
            return None
        p.is_favorite = not p.is_favorite
        s.flush()
        return model_to_dict(p)


def render(prompt_id: int, values: dict[str, str]) -> dict:
    """用变量值渲染 prompt 内容；记录使用次数。"""
    with session_scope() as s:
        p = s.get(Prompt, prompt_id)
        if p is None:
            return {"rendered": "", "error": "Prompt 不存在"}
        rendered = p.content
        for var, val in (values or {}).items():
            rendered = rendered.replace(f"{{{var}}}", str(val))
        p.usage_count += 1
        p.last_used_at = datetime.utcnow()
        return {"rendered": rendered, "title": p.title, "variables": p.variables}


def get_categories() -> list[dict]:
    return PROMPT_CATEGORIES


def category_counts() -> dict[str, int]:
    with session_scope() as s:
        rows = s.execute(
            select(Prompt.category, func.count(Prompt.id))
            .group_by(Prompt.category)
        ).all()
        return {r[0] or "other": r[1] for r in rows}


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at", "usage_count", "last_used_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}
