"""AI 域模型：api_credentials / voice_records / ai_messages。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UuidMixin


class ApiCredential(UuidMixin, TimestampMixin, Base):
    """AI 服务凭证（API Key 加密存储）。"""

    __tablename__ = "api_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    capability: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # llm / stt / ocr / tts
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    # openai / anthropic / azure / google / xunfei / aliyun / ollama / custom
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # 用户给的别名，如"我的 OpenAI"

    api_key_encrypted: Mapped[str | None] = mapped_column(Text)
    endpoint: Mapped[str | None] = mapped_column(String(500))
    model: Mapped[str | None] = mapped_column(String(100))
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class VoiceRecord(UuidMixin, Base):
    """语音录音记录。"""

    __tablename__ = "voice_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audio_path: Mapped[str | None] = mapped_column(String(500))
    transcript: Mapped[str | None] = mapped_column(Text)
    duration_seconds: Mapped[int | None] = mapped_column(Integer)

    classification: Mapped[dict | None] = mapped_column(JSON)
    # {target_module, confidence, fields, reason}

    archived_to_entity_type: Mapped[str | None] = mapped_column(String(50))
    archived_to_entity_id: Mapped[int | None] = mapped_column(Integer)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime)

    stt_provider: Mapped[str | None] = mapped_column(String(50))
    llm_provider: Mapped[str | None] = mapped_column(String(50))

    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)


class AiMessage(Base):
    """AI 助手对话历史。"""

    __tablename__ = "ai_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    # user / assistant / system / tool
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict | None] = mapped_column(JSON)
    # {model, prompt_tokens, completion_tokens, tool_calls}
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
