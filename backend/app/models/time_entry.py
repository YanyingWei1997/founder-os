"""工时记录模型（打卡）。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UuidMixin


class TimeEntry(UuidMixin, TimestampMixin, Base):
    """单次工时记录。"""

    __tablename__ = "time_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    start_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime, index=True)
    # end_at 为 NULL → 正在进行中的计时
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    # 持续分钟数，end_at 设置后由服务层自动算

    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id"), index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), index=True)

    task_type: Mapped[str | None] = mapped_column(String(30), index=True)
    # client_work / internal / learning / sales / admin / break

    notes: Mapped[str | None] = mapped_column(Text)

    source: Mapped[str] = mapped_column(String(20), default="timer", nullable=False)
    # timer / manual / voice
