"""OpenAI Whisper / 兼容 API 客户端。"""

from __future__ import annotations

import httpx

from app.integrations.stt.base import STTClient, TranscriptionResult


class OpenAIWhisperClient(STTClient):
    DEFAULT_MODEL = "whisper-1"
    DEFAULT_ENDPOINT = "https://api.openai.com/v1"

    def __init__(self, api_key: str, endpoint: str | None = None, default_model: str | None = None):
        self.api_key = api_key
        self.endpoint = (endpoint or self.DEFAULT_ENDPOINT).rstrip("/")
        self.default_model = default_model or self.DEFAULT_MODEL

    def transcribe(self, audio_bytes, *, audio_format="webm", language=None):
        files = {"file": (f"audio.{audio_format}", audio_bytes, f"audio/{audio_format}")}
        data = {"model": self.default_model}
        if language:
            data["language"] = language

        headers = {"Authorization": f"Bearer {self.api_key}"}
        with httpx.Client(timeout=120.0) as client:
            r = client.post(
                f"{self.endpoint}/audio/transcriptions",
                files=files,
                data=data,
                headers=headers,
            )
            r.raise_for_status()
            result = r.json()

        return TranscriptionResult(
            text=result.get("text", ""),
            language=result.get("language"),
        )

    def ping(self) -> bool:
        # Whisper 没有 lightweight ping endpoint，发个超短音频又太麻烦
        # 通过 OpenAI 的 /models 接口探测
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.get(
                    f"{self.endpoint}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                return r.status_code == 200
        except Exception:
            return False
