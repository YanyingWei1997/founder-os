"""知识资产域模型：prompts / project_retrospectives / assets。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UuidMixin


class Prompt(UuidMixin, TimestampMixin, Base):
    """提示词模板。"""

    __tablename__ = "prompts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(50), index=True)
    # writing / proposal / defense / paper_review / client / finance / learning / other

    content: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # 占位符列表，如 ["客户名", "项目主题", "目标"]

    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    target_model: Mapped[str | None] = mapped_column(String(50))
    # claude / gpt / deepseek / all

    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime)

    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # 内置预设 prompt，删除时给予警告


class ProjectRetrospective(UuidMixin, TimestampMixin, Base):
    """项目复盘记录。"""

    __tablename__ = "project_retrospectives"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )

    title: Mapped[str | None] = mapped_column(String(200))

    # 4 项标准复盘内容
    highlights: Mapped[str | None] = mapped_column(Text)
    # 亮点 / 做得好的地方
    issues: Mapped[str | None] = mapped_column(Text)
    # 问题 / 不足
    lessons: Mapped[str | None] = mapped_column(Text)
    # 经验教训
    reusable_assets: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    # 可复用资产：[{name, type, url|content}]，比如"项目 PPT 模板"

    # AI 辅助
    summary: Mapped[str | None] = mapped_column(Text)
    # AI 生成的总结
    voice_record_id: Mapped[int | None] = mapped_column(Integer)

    # 评分
    overall_rating: Mapped[int | None] = mapped_column(Integer)  # 1-5

    author_notes: Mapped[str | None] = mapped_column(Text)


class Asset(UuidMixin, TimestampMixin, Base):
    """通用知识资产：网址书签 / Skill 工作流 / 文本片段。"""

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # link / skill / snippet
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)

    # link 用 url；skill/snippet 用 content
    url: Mapped[str | None] = mapped_column(String(1000))
    content: Mapped[str | None] = mapped_column(Text)

    category: Mapped[str | None] = mapped_column(String(50), index=True)
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    icon: Mapped[str | None] = mapped_column(String(20))   # emoji
    color: Mapped[str | None] = mapped_column(String(20))

    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime)

    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
