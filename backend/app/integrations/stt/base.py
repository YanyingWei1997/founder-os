"""STT 语音识别客户端抽象基类。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class TranscriptionResult:
    text: str
    language: str | None = None
    duration_seconds: float | None = None


class STTClient(ABC):
    """所有 STT 实现统一接口。"""

    @abstractmethod
    def transcribe(
        self,
        audio_bytes: bytes,
        *,
        audio_format: str = "webm",
        language: str | None = None,
    ) -> TranscriptionResult: ...

    @abstractmethod
    def ping(self) -> bool: ...
