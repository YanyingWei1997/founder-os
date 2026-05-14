"""Anthropic Claude 客户端。"""

from __future__ import annotations

import httpx

from app.integrations.llm.base import LLMClient, LLMMessage, LLMResponse


class AnthropicClient(LLMClient):
    DEFAULT_MODEL = "claude-haiku-4-5-20251001"
    DEFAULT_ENDPOINT = "https://api.anthropic.com/v1"
    API_VERSION = "2023-06-01"

    def __init__(self, api_key: str, endpoint: str | None = None, default_model: str | None = None):
        self.api_key = api_key
        self.endpoint = (endpoint or self.DEFAULT_ENDPOINT).rstrip("/")
        self.default_model = default_model or self.DEFAULT_MODEL

    def chat(self, messages, *, model=None, temperature=0.7, max_tokens=None, response_format=None):
        system_parts = [m.content for m in messages if m.role == "system"]
        chat_msgs = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]

        payload = {
            "model": model or self.default_model,
            "messages": chat_msgs,
            "max_tokens": max_tokens or 4096,
            "temperature": temperature,
        }
        if system_parts:
            payload["system"] = "\n\n".join(system_parts)

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60.0) as client:
            r = client.post(f"{self.endpoint}/messages", json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()

        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        usage = data.get("usage", {})
        return LLMResponse(
            content=text,
            model=data.get("model", payload["model"]),
            prompt_tokens=usage.get("input_tokens", 0),
            completion_tokens=usage.get("output_tokens", 0),
        )

    def ping(self) -> bool:
        try:
            resp = self.chat(
                [LLMMessage(role="user", content="ping")],
                max_tokens=10,
            )
            return bool(resp.content)
        except Exception:
            return False
