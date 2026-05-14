"""待办事项模型。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UuidMixin


class Todo(UuidMixin, TimestampMixin, Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    # 状态优先级
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False, index=True)
    # pending / in_progress / done / canceled / deferred
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    # low / medium / high / urgent

    # 时间
    start_at: Mapped[datetime | None] = mapped_column(DateTime)
    due_date: Mapped[datetime | None] = mapped_column(DateTime, index=True)
    reminder_at: Mapped[datetime | None] = mapped_column(DateTime, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)

    # GTD / 精力管理
    energy_level: Mapped[str | None] = mapped_column(String(20))
    # deep / shallow / routine
    context: Mapped[str | None] = mapped_column(String(50))
    # @home / @computer / @phone / @errands / 自定义

    # 预估 / 实际
    estimated_minutes: Mapped[int | None] = mapped_column(Integer)
    actual_minutes: Mapped[int | None] = mapped_column(Integer)
    postponed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # 关联
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("todos.id"))
    url: Mapped[str | None] = mapped_column(String(500))

    # 来源
    source: Mapped[str] = mapped_column(String(30), default="manual", nullable=False)
    # manual / voice / auto_from_project / auto_from_retro / customer_followup
    voice_record_id: Mapped[int | None] = mapped_column(Integer)

    # 其他
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # 自引用：子任务
    subtasks: Mapped[list["Todo"]] = relationship(
        "Todo", backref="parent", remote_side="Todo.id"
    )
