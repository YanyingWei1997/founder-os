"""客户域服务：客户、联系人、联系记录 CRUD。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select

from app.core.database import session_scope
from app.models import Contact, Customer, CustomerInteraction
from app.services._common import model_to_dict, models_to_list


def list_customers(
    *,
    include_archived: bool = False,
    pipeline_stage: str | None = None,
    importance_level: str | None = None,
    search: str | None = None,
) -> list[dict]:
    with session_scope() as s:
        stmt = select(Customer).order_by(Customer.updated_at.desc())
        if not include_archived:
            stmt = stmt.where(Customer.archived.is_(False))
        if pipeline_stage:
            stmt = stmt.where(Customer.pipeline_stage == pipeline_stage)
        if importance_level:
            stmt = stmt.where(Customer.importance_level == importance_level)
        if search:
            like = f"%{search}%"
            stmt = stmt.where(Customer.name.like(like) | Customer.short_name.like(like))
        return models_to_list(s.scalars(stmt).all())


def get_customer(customer_id: int) -> dict | None:
    with session_scope() as s:
        return model_to_dict(s.get(Customer, customer_id))


def create_customer(data: dict[str, Any]) -> dict:
    with session_scope() as s:
        c = Customer(**_clean_customer_data(data))
        s.add(c)
        s.flush()
        return model_to_dict(c)


def update_customer(customer_id: int, data: dict[str, Any]) -> dict | None:
    with session_scope() as s:
        c = s.get(Customer, customer_id)
        if c is None:
            return None
        for k, v in _clean_customer_data(data).items():
            setattr(c, k, v)
        s.flush()
        return model_to_dict(c)


def archive_customer(customer_id: int) -> bool:
    with session_scope() as s:
        c = s.get(Customer, customer_id)
        if c is None:
            return False
        c.archived = True
        c.archived_at = datetime.utcnow()
        return True


def delete_customer(customer_id: int) -> dict:
    """彻底删除客户。关联的项目 customer_id 置 NULL。"""
    from app.models import Project, Transaction, ReceivablePayable
    from sqlalchemy import update
    with session_scope() as s:
        c = s.get(Customer, customer_id)
        if c is None:
            return {"ok": False, "message": "客户不存在"}

        # 统计关联资源（先告诉调用方）
        from sqlalchemy import select, func
        proj_count = s.scalar(select(func.count(Project.id)).where(Project.customer_id == customer_id))
        tx_count = s.scalar(select(func.count(Transaction.id)).where(Transaction.customer_id == customer_id))
        recv_count = s.scalar(select(func.count(ReceivablePayable.id)).where(ReceivablePayable.customer_id == customer_id))

        # 解除关联（不级联删除项目/交易）
        s.execute(update(Project).where(Project.customer_id == customer_id).values(customer_id=None))
        s.execute(update(Transaction).where(Transaction.customer_id == customer_id).values(customer_id=None))
        s.execute(update(ReceivablePayable).where(ReceivablePayable.customer_id == customer_id).values(customer_id=None))

        # 删客户（联系人、联系记录会级联删除）
        s.delete(c)

        return {
            "ok": True,
            "unlinked_projects": proj_count or 0,
            "unlinked_transactions": tx_count or 0,
            "unlinked_receivables": recv_count or 0,
        }


def _clean_customer_data(data: dict[str, Any]) -> dict[str, Any]:
    """过滤掉不允许直接设置的字段（id / uuid / 时间戳）。"""
    blocked = {"id", "uuid", "created_at", "updated_at", "archived_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Contacts ----


def list_contacts(customer_id: int) -> list[dict]:
    with session_scope() as s:
        stmt = (
            select(Contact)
            .where(Contact.customer_id == customer_id)
            .order_by(Contact.is_primary.desc(), Contact.name)
        )
        return models_to_list(s.scalars(stmt).all())


def create_contact(customer_id: int, data: dict[str, Any]) -> dict:
    with session_scope() as s:
        contact = Contact(customer_id=customer_id, **_clean_contact_data(data))
        s.add(contact)
        s.flush()
        return model_to_dict(contact)


def _clean_contact_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "customer_id", "created_at", "updated_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}


# ---- Customer Interactions ----


def list_interactions(customer_id: int, limit: int = 50) -> list[dict]:
    with session_scope() as s:
        stmt = (
            select(CustomerInteraction)
            .where(CustomerInteraction.customer_id == customer_id)
            .order_by(CustomerInteraction.happened_at.desc())
            .limit(limit)
        )
        return models_to_list(s.scalars(stmt).all())


def create_interaction(customer_id: int, data: dict[str, Any]) -> dict:
    """新建客户联系记录。若 next_action 被填写则自动创建对应待办。"""
    with session_scope() as s:
        payload = _clean_interaction_data(data)
        if "happened_at" in payload and isinstance(payload["happened_at"], str):
            payload["happened_at"] = datetime.fromisoformat(
                payload["happened_at"].replace("Z", "+00:00")
            )
        ix = CustomerInteraction(
            customer_id=customer_id,
            created_at=datetime.utcnow(),
            **payload,
        )
        s.add(ix)
        s.flush()
        result = model_to_dict(ix)

    # 钩子：next_action 被填写 → 自动创建对应待办
    next_action = data.get("next_action")
    if next_action:
        from app.services import todo_service

        due = data.get("next_action_date")
        due_str = None
        if due:
            if isinstance(due, str) and len(due) == 10:
                due_str = due + "T09:00:00"
            elif isinstance(due, str):
                due_str = due
        try:
            todo_service.create_todo({
                "title": next_action,
                "description": f"来自客户联系记录：{data.get('subject', '')}",
                "priority": "medium",
                "due_date": due_str,
                "customer_id": customer_id,
                "source": "customer_followup",
            })
        except Exception:
            # 静默失败，不影响联系记录主流程
            pass

    return result


def _clean_interaction_data(data: dict[str, Any]) -> dict[str, Any]:
    blocked = {"id", "customer_id", "created_at"}
    return {k: v for k, v in data.items() if k not in blocked and v is not None}
