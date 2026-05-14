"""客户域模型：customers / contacts / customer_interactions。"""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import ArchivableMixin, Base, TimestampMixin, UuidMixin

if TYPE_CHECKING:
    from app.models.project import Project


class Customer(UuidMixin, TimestampMixin, ArchivableMixin, Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    short_name: Mapped[str | None] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(20), default="company", nullable=False)
    # company / individual

    # 分类标记
    importance_level: Mapped[str] = mapped_column(String(1), default="B", nullable=False)
    # A / B / C
    industry: Mapped[str | None] = mapped_column(String(100))
    size: Mapped[str | None] = mapped_column(String(20))
    # personal / small / medium / large
    pipeline_stage: Mapped[str] = mapped_column(String(20), default="lead", nullable=False)
    # lead / qualified / negotiating / won / active / dormant / lost
    dormant_threshold_days: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    # 来源与时间
    source: Mapped[str | None] = mapped_column(String(100))
    acquisition_date: Mapped[date | None] = mapped_column(Date)
    first_cooperation_date: Mapped[date | None] = mapped_column(Date)

    # 基础信息
    website: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text)
    payment_preference: Mapped[str | None] = mapped_column(String(20))
    # bank_transfer / alipay / wechat / cash / other

    # 开票信息
    tax_id: Mapped[str | None] = mapped_column(String(50))
    billing_address: Mapped[str | None] = mapped_column(Text)
    billing_phone: Mapped[str | None] = mapped_column(String(50))
    bank_name: Mapped[str | None] = mapped_column(String(100))
    bank_account: Mapped[str | None] = mapped_column(String(50))
    billing_email: Mapped[str | None] = mapped_column(String(255))

    # 其他
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    # 关系
    contacts: Mapped[list["Contact"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
    interactions: Mapped[list["CustomerInteraction"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
    projects: Mapped[list["Project"]] = relationship(back_populates="customer")


class Contact(TimestampMixin, Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str | None] = mapped_column(String(100))
    department: Mapped[str | None] = mapped_column(String(100))
    role: Mapped[str | None] = mapped_column(String(20))
    # decision_maker / influencer / executor
    birthday: Mapped[date | None] = mapped_column(Date)

    phone: Mapped[str | None] = mapped_column(String(50))
    mobile: Mapped[str | None] = mapped_column(String(50))
    email: Mapped[str | None] = mapped_column(String(255))
    wechat: Mapped[str | None] = mapped_column(String(100))

    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    customer: Mapped["Customer"] = relationship(back_populates="contacts")


class CustomerInteraction(Base):
    __tablename__ = "customer_interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_id: Mapped[int | None] = mapped_column(ForeignKey("contacts.id"))

    interaction_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # phone / email / wechat / meeting / voice_note / other
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str | None] = mapped_column(Text)
    happened_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String(20))
    # positive / neutral / negative
    important: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attachments: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    next_action: Mapped[str | None] = mapped_column(Text)
    next_action_date: Mapped[date | None] = mapped_column(Date)

    source: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)
    voice_record_id: Mapped[int | None] = mapped_column(Integer)
    # FK 暂留空，Phase 3 加 voice_records 表后再约束

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="interactions")
