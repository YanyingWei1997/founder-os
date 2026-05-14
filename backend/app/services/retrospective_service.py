"""项目复盘服务。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import desc, select

from app.core.database import session_scope
from app.integrations.llm.base import LLMMessage
from app.integrations.registry import get_default_llm
from app.models import Project, ProjectRetrospective
from app.services._common import model_to_dict, models_to_list


def list_retrospectives(project_id: int | None = None) -> list[dict]:
    with session_scope() as s:
        stmt = select(ProjectRetrospective).order_by(desc(ProjectRetrospective.created_at))
        if project_id:
            stmt = stmt.where(ProjectRetrospective.project_id == project_id)
        return models_to_list(s.scalars(stmt).all())


def get_retrospective(retro_id: int) -> dict | None:
    with session_scope() as s:
        return model_to_dict(s.get(ProjectRetrospective, retro_id))


def create_retrospective(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        payload = _clean(data)
        r = ProjectRetrospective(**payload)
        s.add(r)
        s.flush()
        return model_to_dict(r)


def update_retrospective(retro_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        r = s.get(ProjectRetrospective, retro_id)
        if r is None:
            return None
        for k, v in _clean(data).items():
            setattr(r, k, v)
        s.flush()
        return model_to_dict(r)


def delete_retrospective(retro_id: int) -> bool:
    with session_scope() as s:
        r = s.get(ProjectRetrospective, retro_id)
        if r is None:
            return False
        s.delete(r)
        return True


def generate_summary(retro_id: int) -> dict:
    """调 LLM 基于亮点/问题/经验生成执行总结。"""
    llm = get_default_llm()
    if llm is None:
        return {"error": "未配置 LLM"}

    with session_scope() as s:
        r = s.get(ProjectRetrospective, retro_id)
        if r is None:
            return {"error": "Retrospective 不存在"}
        proj = s.get(Project, r.project_id) if r.project_id else None
        retro_data = {
            "project_name": proj.name if proj else "未知项目",
            "project_type": proj.project_type if proj else None,
            "highlights": r.highlights,
            "issues": r.issues,
            "lessons": r.lessons,
            "assets": r.reusable_assets,
        }

    prompt = f"""请基于以下项目复盘内容，生成一段 200 字以内的执行总结。

项目：{retro_data['project_name']}（{retro_data['project_type'] or '未指定类型'}）

亮点：
{retro_data['highlights'] or '（未填写）'}

问题：
{retro_data['issues'] or '（未填写）'}

经验教训：
{retro_data['lessons'] or '（未填写）'}

可复用资产：
{json.dumps(retro_data['assets'], ensure_ascii=False) if retro_data['assets'] else '（无）'}

请用中文写一段连贯的总结，提炼最关键的 2-3 条经验。"""

    resp = llm.chat([LLMMessage(role="user", content=prompt)], temperature=0.5)

    with session_scope() as s:
        r = s.get(ProjectRetrospective, retro_id)
        if r:
            r.summary = resp.content
            s.flush()

    return {"summary": resp.content}


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}
