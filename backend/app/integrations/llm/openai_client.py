"""OpenAI / 兼容 OpenAI API 的客户端（也支持 DeepSeek / Moonshot / Ollama 等）。"""

from __future__ import annotations

import httpx

from app.integrations.llm.base import LLMClient, LLMMessage, LLMResponse


class OpenAICompatibleClient(LLMClient):
    """OpenAI Chat Completions API 兼容客户端。"""

    DEFAULT_MODEL = "gpt-4o-mini"
    DEFAULT_ENDPOINT = "https://api.openai.com/v1"

    def __init__(self, api_key: str, endpoint: str | None = None, default_model: str | None = None):
        self.api_key = api_key
        self.endpoint = (endpoint or self.DEFAULT_ENDPOINT).rstrip("/")
        self.default_model = default_model or self.DEFAULT_MODEL

    def chat(self, messages, *, model=None, temperature=0.7, max_tokens=None, response_format=None):
        payload = {
            "model": model or self.default_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens
        if response_format == "json":
            payload["response_format"] = {"type": "json_object"}

        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        with httpx.Client(timeout=60.0) as client:
            r = client.post(f"{self.endpoint}/chat/completions", json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()

        choice = data["choices"][0]
        usage = data.get("usage", {})
        return LLMResponse(
            content=choice["message"]["content"],
            model=data.get("model", payload["model"]),
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
        )

    def ping(self) -> bool:
        try:
            resp = self.chat(
                [LLMMessage(role="user", content="ping")],
                max_tokens=5,
            )
            return bool(resp.content)
        except Exception:
            return False
