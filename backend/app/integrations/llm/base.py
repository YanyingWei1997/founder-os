"""LLM 客户端抽象基类。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMMessage:
    role: str  # system / user / assistant
    content: str


@dataclass
class LLMResponse:
    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMClient(ABC):
    """所有 LLM 实现统一接口。"""

    @abstractmethod
    def chat(
        self,
        messages: list[LLMMessage],
        *,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        response_format: str | None = None,  # "json" 强制 JSON 输出
    ) -> LLMResponse: ...

    @abstractmethod
    def ping(self) -> bool:
        """测试连通性 — 返回 True 表示可用。"""
        ...
