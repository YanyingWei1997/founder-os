"""AI 服务凭证管理。"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from app.core.crypto import decrypt, encrypt, mask
from app.core.database import session_scope
from app.integrations.registry import (
    build_llm_client,
    build_stt_client,
    get_provider_catalog,
)
from app.models import ApiCredential
from app.services._common import model_to_dict


def _to_dict(cred: ApiCredential) -> dict:
    """ORM 转 dict，自动脱敏 api_key。"""
    d = model_to_dict(cred)
    if d:
        raw = decrypt(cred.api_key_encrypted) if cred.api_key_encrypted else ""
        d["api_key_masked"] = mask(raw)
        d.pop("api_key_encrypted", None)
    return d


def list_credentials() -> list[dict]:
    with session_scope() as s:
        stmt = select(ApiCredential).order_by(
            ApiCredential.capability, ApiCredential.is_default.desc(), ApiCredential.id
        )
        return [_to_dict(c) for c in s.scalars(stmt).all()]


def create_credential(data: dict[str, Any]) -> dict:
    raw_key = data.pop("api_key", None) or ""
    with session_scope() as s:
        if data.get("is_default"):
            # 取消同 capability 下其他 default
            _clear_default(s, data.get("capability"))
        cred = ApiCredential(
            capability=data.get("capability"),
            provider=data.get("provider"),
            name=data.get("name") or f"{data.get('provider', '')} 凭证",
            api_key_encrypted=encrypt(raw_key) if raw_key else None,
            endpoint=data.get("endpoint") or None,
            model=data.get("model") or None,
            config=data.get("config") or {},
            is_default=bool(data.get("is_default", False)),
            is_enabled=bool(data.get("is_enabled", True)),
        )
        s.add(cred)
        s.flush()
        return _to_dict(cred)


def update_credential(credential_id: int, data: dict[str, Any]) -> dict | None:
    raw_key = data.pop("api_key", None)
    with session_scope() as s:
        cred = s.get(ApiCredential, credential_id)
        if cred is None:
            return None
        if data.get("is_default"):
            _clear_default(s, cred.capability, exclude_id=cred.id)
        for k in ["provider", "name", "endpoint", "model", "config", "is_default", "is_enabled"]:
            if k in data and data[k] is not None:
                setattr(cred, k, data[k])
        if raw_key:
            cred.api_key_encrypted = encrypt(raw_key)
        s.flush()
        return _to_dict(cred)


def delete_credential(credential_id: int) -> bool:
    with session_scope() as s:
        cred = s.get(ApiCredential, credential_id)
        if cred is None:
            return False
        s.delete(cred)
        return True


def test_credential(credential_id: int) -> dict:
    """实际调一次远端接口验证可用性。"""
    with session_scope() as s:
        cred = s.get(ApiCredential, credential_id)
        if cred is None:
            return {"ok": False, "message": "凭证不存在"}
        s.expunge(cred)

    try:
        if cred.capability == "llm":
            client = build_llm_client(cred)
            ok = client.ping()
        elif cred.capability == "stt":
            client = build_stt_client(cred)
            ok = client.ping()
        else:
            return {"ok": False, "message": f"暂不支持测试 {cred.capability}"}
    except Exception as e:
        return {"ok": False, "message": str(e)}

    return {"ok": ok, "message": "测试通过" if ok else "测试失败（请检查 Key / endpoint / 模型）"}


def get_catalog() -> dict:
    return get_provider_catalog()


def create_from_preset(preset_key: str, api_key: str) -> dict:
    """根据预设模板 + API Key 一键创建凭证。"""
    catalog = get_provider_catalog()
    preset = next((p for p in catalog.get("presets", []) if p["key"] == preset_key), None)
    if preset is None:
        raise ValueError(f"未找到预设 {preset_key}")

    is_first = True
    with session_scope() as s:
        from sqlalchemy import select
        existing = s.scalar(
            select(ApiCredential).where(ApiCredential.capability == preset["capability"])
        )
        is_first = existing is None

    return create_credential({
        "capability": preset["capability"],
        "provider": preset["provider"],
        "name": preset["name"],
        "model": preset["model"],
        "endpoint": preset.get("endpoint"),
        "api_key": api_key or "local",
        "is_default": is_first,
        "is_enabled": True,
    })


def create_from_company(
    company_id: str,
    api_key: str,
    model: str,
    endpoint: str | None = None,
    capability: str = "llm",
) -> dict:
    """按公司 + 用户选的模型创建凭证。"""
    catalog = get_provider_catalog()
    company = next((c for c in catalog.get("companies", []) if c["id"] == company_id), None)
    if company is None:
        raise ValueError(f"未找到公司 {company_id}")
    if not model:
        raise ValueError("请选择或输入模型名称")

    # 找对应的 provider 配置（默认 endpoint）
    provider_id = "openai_whisper" if capability == "stt" else company_id
    provider_cfg = next(
        (p for p in catalog.get(capability, []) if p["provider"] == provider_id),
        None,
    )
    final_endpoint = endpoint or (provider_cfg or {}).get("default_endpoint")

    is_first = True
    with session_scope() as s:
        from sqlalchemy import select
        existing = s.scalar(
            select(ApiCredential).where(ApiCredential.capability == capability)
        )
        is_first = existing is None

    return create_credential({
        "capability": capability,
        "provider": provider_id,
        "name": f"{company['label']} · {model}",
        "model": model,
        "endpoint": final_endpoint,
        "api_key": api_key or "local",
        "is_default": is_first,
        "is_enabled": True,
    })


def _clear_default(session, capability: str, exclude_id: int | None = None):
    stmt = select(ApiCredential).where(
        ApiCredential.capability == capability,
        ApiCredential.is_default.is_(True),
    )
    if exclude_id:
        stmt = stmt.where(ApiCredential.id != exclude_id)
    for c in session.scalars(stmt).all():
        c.is_default = False
