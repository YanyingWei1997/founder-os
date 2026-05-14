"""SQLAlchemy 基类与公共 mixin。"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    """所有模型的基类。"""


class TimestampMixin:
    """统一时间戳。"""

    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=now_utc, onupdate=now_utc, nullable=False
    )


class UuidMixin:
    """业务标识 UUID — 便于未来跨设备同步。"""

    uuid: Mapped[str] = mapped_column(
        String(36), default=new_uuid, unique=True, nullable=False, index=True
    )


class ArchivableMixin:
    """软删除支持。"""

    archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
