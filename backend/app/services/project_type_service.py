"""项目类型字典服务（用户自定义，支持批量创建）。"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select, update

from app.core.database import session_scope
from app.models import Project, ProjectType
from app.services._common import model_to_dict, models_to_list


# 颜色轮转表（批量创建时自动分配）
COLOR_PALETTE = [
    "#fcc40e", "#3b82f6", "#8b5cf6", "#ef4444",
    "#10b981", "#ec4899", "#f97316", "#06b6d4",
    "#6366f1", "#84cc16", "#f59e0b", "#a855f7",
]

# 分隔符：空格、半/全角逗号、半/全角分号、换行、Tab、顿号
_SEP_PATTERN = re.compile(r"[\s,，;；、\n\t]+")


def list_types(*, include_archived: bool = False) -> list[dict]:
    with session_scope() as s:
        stmt = select(ProjectType).order_by(ProjectType.sort_order, ProjectType.id)
        if not include_archived:
            stmt = stmt.where(ProjectType.archived.is_(False))
        return models_to_list(s.scalars(stmt).all())


def create_type(data: dict[str, Any]) -> dict:
    label = (data.get("label") or "").strip()
    if not label:
        raise ValueError("分类名称不能为空")
    with session_scope() as s:
        existing = s.scalar(select(ProjectType).where(ProjectType.label == label))
        if existing:
            return model_to_dict(existing)
        # 自动分配排序和颜色
        max_order = s.scalar(select(ProjectType.sort_order).order_by(ProjectType.sort_order.desc()))
        next_order = (max_order or 0) + 1
        color = data.get("color") or COLOR_PALETTE[next_order % len(COLOR_PALETTE)]
        t = ProjectType(
            label=label,
            description=data.get("description"),
            color=color,
            icon=data.get("icon"),
            sort_order=next_order,
        )
        s.add(t)
        s.flush()
        return model_to_dict(t)


def batch_create(text: str) -> dict:
    """从用户输入文本批量创建多条。
    支持分隔符：空格、逗号（中英文）、分号（中英文）、顿号、换行、Tab。
    """
    if not text or not text.strip():
        return {"created": [], "skipped": [], "total": 0}

    raw_items = _SEP_PATTERN.split(text.strip())
    cleaned = []
    seen = set()
    for item in raw_items:
        label = item.strip()
        if not label:
            continue
        if label in seen:
            continue
        seen.add(label)
        cleaned.append(label)

    created = []
    skipped = []
    with session_scope() as s:
        max_order = s.scalar(select(ProjectType.sort_order).order_by(ProjectType.sort_order.desc())) or 0
        for i, label in enumerate(cleaned):
            existing = s.scalar(select(ProjectType).where(ProjectType.label == label))
            if existing:
                skipped.append(label)
                continue
            color = COLOR_PALETTE[(max_order + i + 1) % len(COLOR_PALETTE)]
            t = ProjectType(
                label=label,
                color=color,
                sort_order=max_order + i + 1,
            )
            s.add(t)
            s.flush()
            created.append(model_to_dict(t))

    return {
        "created": created,
        "skipped": skipped,
        "total": len(created),
    }


def update_type(type_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        t = s.get(ProjectType, type_id)
        if t is None:
            return None
        old_label = t.label
        for k, v in data.items():
            if k in ("label", "description", "color", "icon", "sort_order", "archived"):
                setattr(t, k, v)
        s.flush()
        new_label = t.label
        # 若 label 改名，同步更新所有项目的 project_type 字段
        if old_label != new_label and old_label:
            s.execute(
                update(Project)
                .where(Project.project_type == old_label)
                .values(project_type=new_label)
            )
        return model_to_dict(t)


def delete_type(type_id: int) -> dict:
    """删除类型。关联的项目 project_type 置 NULL。"""
    with session_scope() as s:
        t = s.get(ProjectType, type_id)
        if t is None:
            return {"ok": False, "message": "类型不存在"}
        # 清除关联项目的类型字段
        s.execute(
            update(Project)
            .where(Project.project_type == t.label)
            .values(project_type=None)
        )
        s.delete(t)
        return {"ok": True}


def reorder_types(ids_in_order: list[int]) -> bool:
    with session_scope() as s:
        for order, type_id in enumerate(ids_in_order):
            t = s.get(ProjectType, type_id)
            if t:
                t.sort_order = order
        return True
