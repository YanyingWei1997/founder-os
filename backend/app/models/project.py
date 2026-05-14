"""项目域模型：projects / project_milestones / project_deliverables。"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import ArchivableMixin, Base, TimestampMixin, UuidMixin

if TYPE_CHECKING:
    from app.models.customer import Customer


class Project(UuidMixin, TimestampMixin, ArchivableMixin, Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True)

    # 项目分类
    project_type: Mapped[str | None] = mapped_column(String(20))
    # consulting / development / training / writing / research / other
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False, index=True)
    # draft / active / paused / done / canceled
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    # low / medium / high / urgent
    risk_level: Mapped[str] = mapped_column(String(20), default="low", nullable=False)
    # low / medium / high

    # 时间
    start_date: Mapped[date | None] = mapped_column(Date)
    planned_end_date: Mapped[date | None] = mapped_column(Date)
    actual_end_date: Mapped[date | None] = mapped_column(Date)

    # 财务
    contract_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    estimated_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    actual_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(3), default="CNY", nullable=False)
    payment_terms: Mapped[str | None] = mapped_column(Text)
    tax_invoice_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # 运营分析
    acquisition_channel: Mapped[str | None] = mapped_column(String(100))
    client_satisfaction: Mapped[int | None] = mapped_column(Integer)  # 1-5

    # 进度 / 视觉
    description: Mapped[str | None] = mapped_column(Text)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    color: Mapped[str | None] = mapped_column(String(7))  # #RRGGBB
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # 关系
    customer: Mapped["Customer | None"] = relationship(back_populates="projects")
    milestones: Mapped[list["ProjectMilestone"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    deliverables: Mapped[list["ProjectDeliverable"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ProjectMilestone(TimestampMixin, Base):
    __tablename__ = "project_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    completed_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    # pending / done / delayed
    description: Mapped[str | None] = mapped_column(Text)
    deliverable_url: Mapped[str | None] = mapped_column(String(500))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="milestones")


class ProjectDeliverable(TimestampMixin, Base):
    __tablename__ = "project_deliverables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    # pending / in_progress / delivered / accepted
    delivered_at: Mapped[date | None] = mapped_column(Date)
    file_path: Mapped[str | None] = mapped_column(String(500))
    url: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="deliverables")
