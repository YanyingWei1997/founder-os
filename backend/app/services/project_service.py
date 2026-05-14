"""项目域服务：项目、里程碑、交付物 CRUD。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select

from app.core.database import session_scope
from app.models import Project, ProjectDeliverable, ProjectMilestone
from app.services._common import model_to_dict, models_to_list, next_project_code


def list_projects(
    *,
    include_archived: bool = False,
    status: str | None = None,
    customer_id: int | None = None,
    search: str | None = None,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(Project).order_by(Project.updated_at.desc())
        if not include_archived:
            stmt = stmt.where(Project.archived.is_(False))
        if status:
            stmt = stmt.where(Project.status == status)
        if customer_id:
            stmt = stmt.where(Project.customer_id == customer_id)
        if search:
            like = f"%{search}%"
            stmt = stmt.where(Project.name.like(like) | Project.code.like(like))
        return models_to_list(s.scalars(stmt).all())


def get_project(project_id: int) -> dict | None:
    with session_scope() as s:
        return model_to_dict(s.get(Project, project_id))


def create_project(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        payload = _clean_project_data(data)
        if "code" not in payload or not payload.get("code"):
            payload["code"] = next_project_code(s)
        p = Project(**payload)
        s.add(p)
        s.flush()
        return model_to_dict(p)


def update_project(project_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        p = s.get(Project, project_id)
        if p is None:
            return None
        for k, v in _clean_project_data(data).items():
            setattr(p, k, v)
        s.flush()
        return model_to_dict(p)


def archive_project(project_id: int) -> bool:
    with session_scope() as s:
        p = s.get(Project, project_id)
        if p is None:
            return False
        p.archived = True
        p.archived_at = datetime.utcnow()
        return True


def _clean_project_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "uuid", "created_at", "updated_at", "archived_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Milestones ----


def list_milestones(project_id: int) -> list[dict]:
    with session_scope() as s:
        stmt = (
            select(ProjectMilestone)
            .where(ProjectMilestone.project_id == project_id)
            .order_by(ProjectMilestone.sort_order, ProjectMilestone.target_date)
        )
        return models_to_list(s.scalars(stmt).all())


def create_milestone(project_id: int, data: dict[str, Any]) -> dict:
    with session_scope() as s:
        m = ProjectMilestone(project_id=project_id, **_clean_milestone_data(data))
        s.add(m)
        s.flush()
        return model_to_dict(m)


def _clean_milestone_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "project_id", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Deliverables ----


def list_deliverables(project_id: int) -> list[dict]:
    with session_scope() as s:
        stmt = (
            select(ProjectDeliverable)
            .where(ProjectDeliverable.project_id == project_id)
            .order_by(ProjectDeliverable.sort_order)
        )
        return models_to_list(s.scalars(stmt).all())


def create_deliverable(project_id: int, data: dict[str, Any]) -> dict:
    with session_scope() as s:
        d = ProjectDeliverable(project_id=project_id, **_clean_deliverable_data(data))
        s.add(d)
        s.flush()
        return model_to_dict(d)


def _clean_deliverable_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "project_id", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}
