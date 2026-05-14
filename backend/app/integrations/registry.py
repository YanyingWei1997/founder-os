"""供应商注册表 — 把 capability+provider 映射到具体客户端实现。"""

from __future__ import annotations

from typing import Callable

from sqlalchemy import select

from app.core.crypto import decrypt
from app.core.database import session_scope
from app.integrations.llm.anthropic_client import AnthropicClient
from app.integrations.llm.base import LLMClient
from app.integrations.llm.openai_client import OpenAICompatibleClient
from app.integrations.stt.base import STTClient
from app.integrations.stt.openai_whisper import OpenAIWhisperClient
from app.models import ApiCredential


# === 供应商目录（前端选项 + 默认配置）===

PROVIDER_CATALOG = {
    "llm": [
        {"provider": "openai", "label": "OpenAI",
         "default_endpoint": "https://api.openai.com/v1",
         "default_model": "gpt-4o-mini",
         "models": ["gpt-4o", "gpt-4o-mini", "o1", "o1-mini", "gpt-4.1", "gpt-4-turbo"]},
        {"provider": "anthropic", "label": "Anthropic Claude",
         "default_endpoint": "https://api.anthropic.com/v1",
         "default_model": "claude-haiku-4-5-20251001",
         "models": ["claude-opus-4-7", "claude-sonnet-4-6",
                    "claude-haiku-4-5-20251001", "claude-3-5-sonnet-20241022"]},
        {"provider": "deepseek", "label": "DeepSeek",
         "default_endpoint": "https://api.deepseek.com/v1",
         "default_model": "deepseek-chat",
         "models": ["deepseek-chat", "deepseek-reasoner"]},
        {"provider": "minimax", "label": "MiniMax",
         "default_endpoint": "https://api.minimax.chat/v1",
         "default_model": "MiniMax-Text-01",
         "models": ["MiniMax-Text-01", "abab6.5s-chat", "abab6.5-chat", "abab5.5-chat"]},
        {"provider": "zhipu", "label": "智谱 GLM",
         "default_endpoint": "https://open.bigmodel.cn/api/paas/v4",
         "default_model": "glm-4-plus",
         "models": ["glm-4-plus", "glm-4-air", "glm-4-airx",
                    "glm-4-flash", "glm-4", "glm-4-long"]},
        {"provider": "moonshot", "label": "Moonshot Kimi",
         "default_endpoint": "https://api.moonshot.cn/v1",
         "default_model": "moonshot-v1-32k",
         "models": ["moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k", "kimi-k2"]},
        {"provider": "qwen", "label": "阿里通义千问",
         "default_endpoint": "https://dashscope.aliyuncs.com/compatible-mode/v1",
         "default_model": "qwen-plus",
         "models": ["qwen-max", "qwen-plus", "qwen-turbo", "qwen2.5-72b-instruct"]},
        {"provider": "doubao", "label": "火山豆包",
         "default_endpoint": "https://ark.cn-beijing.volces.com/api/v3",
         "default_model": "doubao-pro-32k",
         "models": ["doubao-pro-32k", "doubao-pro-128k", "doubao-lite-32k"]},
        {"provider": "ollama", "label": "本地 Ollama",
         "default_endpoint": "http://localhost:11434/v1",
         "default_model": "llama3.2", "models": []},
        {"provider": "custom", "label": "自定义 OpenAI 兼容",
         "default_endpoint": "", "default_model": "", "models": []},
    ],
    "stt": [
        {"provider": "openai_whisper", "label": "OpenAI Whisper",
         "default_endpoint": "https://api.openai.com/v1",
         "default_model": "whisper-1", "models": ["whisper-1"]},
    ],
}


# 公司元数据：用于前端公司卡片展示
COMPANIES = [
    {
        "id": "openai", "label": "OpenAI", "logo": "AI", "color": "#10a37f",
        "subtitle": "GPT-4o 系列 · 综合最强",
        "tags": ["综合首选", "多模态"], "badge": "推荐", "badge_color": "yellow",
        "capabilities": ["llm", "stt"],
        "key_url": "https://platform.openai.com/api-keys",
    },
    {
        "id": "anthropic", "label": "Anthropic", "logo": "C", "color": "#c96e3b",
        "subtitle": "Claude 系列 · 推理 / 写作",
        "tags": ["逻辑强", "长上下文"], "badge": "推荐", "badge_color": "yellow",
        "capabilities": ["llm"],
        "key_url": "https://console.anthropic.com/settings/keys",
    },
    {
        "id": "deepseek", "label": "DeepSeek", "logo": "DS", "color": "#1e6dff",
        "subtitle": "国产开源 · 价格便宜",
        "tags": ["中文优秀", "便宜"], "badge": "便宜", "badge_color": "green",
        "capabilities": ["llm"],
        "key_url": "https://platform.deepseek.com/api_keys",
    },
    {
        "id": "minimax", "label": "MiniMax", "logo": "MM", "color": "#ff6900",
        "subtitle": "海螺 · 国产多模态",
        "tags": ["语音强", "国产"],
        "capabilities": ["llm"],
        "key_url": "https://platform.minimaxi.com/user-center/basic-information/interface-key",
    },
    {
        "id": "zhipu", "label": "智谱 GLM", "logo": "GLM", "color": "#3a6df0",
        "subtitle": "清华系 · 通用大模型",
        "tags": ["国产", "代码强"],
        "capabilities": ["llm"],
        "key_url": "https://bigmodel.cn/usercenter/apikeys",
    },
    {
        "id": "moonshot", "label": "Moonshot Kimi", "logo": "Ki", "color": "#1a1a1a",
        "subtitle": "Kimi · 长上下文之王",
        "tags": ["128K", "中文"],
        "capabilities": ["llm"],
        "key_url": "https://platform.moonshot.cn/console/api-keys",
    },
    {
        "id": "qwen", "label": "阿里通义千问", "logo": "Qwen", "color": "#615ced",
        "subtitle": "DashScope · 阿里云",
        "tags": ["国产", "多模态"],
        "capabilities": ["llm"],
        "key_url": "https://dashscope.console.aliyun.com/apiKey",
    },
    {
        "id": "doubao", "label": "火山豆包", "logo": "豆", "color": "#1664ff",
        "subtitle": "字节 · 火山方舟",
        "tags": ["字节系", "国产"],
        "capabilities": ["llm"],
        "key_url": "https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
    },
    {
        "id": "ollama", "label": "本地 Ollama", "logo": "🦙", "color": "#000000",
        "subtitle": "完全离线 · 隐私优先",
        "tags": ["离线", "免费"], "no_key": True,
        "capabilities": ["llm"],
        "key_url": "https://ollama.com/download",
    },
    {
        "id": "custom", "label": "自定义", "logo": "⚙", "color": "#6b7280",
        "subtitle": "任何 OpenAI 兼容服务",
        "tags": ["灵活", "私有"],
        "capabilities": ["llm"],
        "key_url": None,
    },
]


# === 推荐预设：填 API Key 即可使用 ===
# 每条 = 一个可直接保存的凭证模板
# 前端"一键配置"区按 capability 分组展示

PRESET_MODELS = [
    # ===== LLM =====
    {
        "key": "gpt-4o-mini",
        "capability": "llm",
        "name": "GPT-4o mini",
        "subtitle": "OpenAI · 性价比首选",
        "provider": "openai",
        "model": "gpt-4o-mini",
        "endpoint": "https://api.openai.com/v1",
        "badge": "推荐",
        "badge_color": "yellow",
        "tags": ["日常使用", "成本低", "速度快"],
        "key_url": "https://platform.openai.com/api-keys",
        "logo": "OPENAI",
        "color": "#10a37f",
    },
    {
        "key": "gpt-4o",
        "capability": "llm",
        "name": "GPT-4o",
        "subtitle": "OpenAI · 旗舰多模态",
        "provider": "openai",
        "model": "gpt-4o",
        "endpoint": "https://api.openai.com/v1",
        "tags": ["综合最强", "多模态"],
        "key_url": "https://platform.openai.com/api-keys",
        "logo": "OPENAI",
        "color": "#10a37f",
    },
    {
        "key": "claude-haiku",
        "capability": "llm",
        "name": "Claude Haiku 4.5",
        "subtitle": "Anthropic · 极速响应",
        "provider": "anthropic",
        "model": "claude-haiku-4-5-20251001",
        "endpoint": "https://api.anthropic.com/v1",
        "badge": "快速",
        "badge_color": "blue",
        "tags": ["速度极快", "成本低"],
        "key_url": "https://console.anthropic.com/settings/keys",
        "logo": "C",
        "color": "#c96e3b",
    },
    {
        "key": "claude-sonnet",
        "capability": "llm",
        "name": "Claude Sonnet 4.6",
        "subtitle": "Anthropic · 综合平衡",
        "provider": "anthropic",
        "model": "claude-sonnet-4-6",
        "endpoint": "https://api.anthropic.com/v1",
        "badge": "推荐",
        "badge_color": "yellow",
        "tags": ["综合表现强", "代码"],
        "key_url": "https://console.anthropic.com/settings/keys",
        "logo": "C",
        "color": "#c96e3b",
    },
    {
        "key": "claude-opus",
        "capability": "llm",
        "name": "Claude Opus 4.7",
        "subtitle": "Anthropic · 最强推理",
        "provider": "anthropic",
        "model": "claude-opus-4-7",
        "endpoint": "https://api.anthropic.com/v1",
        "tags": ["最强推理", "深度分析"],
        "key_url": "https://console.anthropic.com/settings/keys",
        "logo": "C",
        "color": "#c96e3b",
    },
    {
        "key": "deepseek-chat",
        "capability": "llm",
        "name": "DeepSeek Chat",
        "subtitle": "DeepSeek · 国产 + 便宜",
        "provider": "deepseek",
        "model": "deepseek-chat",
        "endpoint": "https://api.deepseek.com/v1",
        "badge": "便宜",
        "badge_color": "green",
        "tags": ["中文优秀", "价格便宜"],
        "key_url": "https://platform.deepseek.com/api_keys",
        "logo": "DS",
        "color": "#1e6dff",
    },
    {
        "key": "deepseek-reasoner",
        "capability": "llm",
        "name": "DeepSeek Reasoner",
        "subtitle": "DeepSeek · 思维链推理",
        "provider": "deepseek",
        "model": "deepseek-reasoner",
        "endpoint": "https://api.deepseek.com/v1",
        "tags": ["推理任务", "思维链"],
        "key_url": "https://platform.deepseek.com/api_keys",
        "logo": "DS",
        "color": "#1e6dff",
    },
    {
        "key": "moonshot-kimi",
        "capability": "llm",
        "name": "Kimi K2",
        "subtitle": "Moonshot · 长上下文",
        "provider": "moonshot",
        "model": "moonshot-v1-128k",
        "endpoint": "https://api.moonshot.cn/v1",
        "tags": ["128K 上下文", "中文"],
        "key_url": "https://platform.moonshot.cn/console/api-keys",
        "logo": "Ki",
        "color": "#1a1a1a",
    },
    {
        "key": "ollama-local",
        "capability": "llm",
        "name": "本地 Ollama",
        "subtitle": "完全离线 · 隐私优先",
        "provider": "ollama",
        "model": "llama3.2",
        "endpoint": "http://localhost:11434/v1",
        "tags": ["离线", "免费", "隐私"],
        "no_key": True,  # 本地无需 API Key
        "key_url": "https://ollama.com/download",
        "logo": "🦙",
        "color": "#000000",
    },
    # ===== STT =====
    {
        "key": "whisper",
        "capability": "stt",
        "name": "OpenAI Whisper",
        "subtitle": "OpenAI · 通用语音转写",
        "provider": "openai_whisper",
        "model": "whisper-1",
        "endpoint": "https://api.openai.com/v1",
        "badge": "推荐",
        "badge_color": "yellow",
        "tags": ["中英文", "多语言"],
        "key_url": "https://platform.openai.com/api-keys",
        "logo": "🎙",
        "color": "#10a37f",
    },
]


def get_provider_catalog() -> dict:
    return {**PROVIDER_CATALOG, "presets": PRESET_MODELS, "companies": COMPANIES}


# === LLM 客户端工厂 ===

_LLM_FACTORIES: dict[str, Callable[[ApiCredential], LLMClient]] = {
    "openai": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "deepseek": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "moonshot": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "minimax": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "zhipu": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "qwen": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "doubao": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "ollama": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted or "ollama"), c.endpoint, c.model),
    "custom": lambda c: OpenAICompatibleClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
    "anthropic": lambda c: AnthropicClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
}

_STT_FACTORIES: dict[str, Callable[[ApiCredential], STTClient]] = {
    "openai_whisper": lambda c: OpenAIWhisperClient(decrypt(c.api_key_encrypted), c.endpoint, c.model),
}


def build_llm_client(credential: ApiCredential) -> LLMClient:
    if credential.provider not in _LLM_FACTORIES:
        raise ValueError(f"Unknown LLM provider: {credential.provider}")
    return _LLM_FACTORIES[credential.provider](credential)


def build_stt_client(credential: ApiCredential) -> STTClient:
    if credential.provider not in _STT_FACTORIES:
        raise ValueError(f"Unknown STT provider: {credential.provider}")
    return _STT_FACTORIES[credential.provider](credential)


# === 查询启用的 / 默认的凭证 ===


def get_default_credential(capability: str) -> ApiCredential | None:
    """返回该能力的默认凭证（先找 is_default=True 的，没有就找第一个 enabled）。"""
    with session_scope() as s:
        stmt = (
            select(ApiCredential)
            .where(ApiCredential.capability == capability)
            .where(ApiCredential.is_enabled.is_(True))
            .order_by(ApiCredential.is_default.desc(), ApiCredential.created_at.desc())
        )
        cred = s.scalars(stmt).first()
        if cred is None:
            return None
        # 把对象 detach（脱离 session）
        s.expunge(cred)
        return cred


def get_default_llm() -> LLMClient | None:
    cred = get_default_credential("llm")
    return build_llm_client(cred) if cred else None


def get_default_stt() -> STTClient | None:
    cred = get_default_credential("stt")
    return build_stt_client(cred) if cred else None
