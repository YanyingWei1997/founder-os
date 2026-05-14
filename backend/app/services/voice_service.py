"""语音录入 + 智能归档服务。"""

from __future__ import annotations

import base64
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.database import session_scope
from app.core.paths import get_recordings_dir
from app.integrations.llm.base import LLMMessage
from app.integrations.registry import get_default_llm, get_default_stt
from app.models import VoiceRecord
from app.services import customer_service, finance_service, todo_service


logger = logging.getLogger(__name__)


CLASSIFY_SYSTEM_PROMPT = """你是一位个人公司管理系统的智能归档助手。用户会用语音说一段话，你需要判断这段话应该归档到哪个模块，并抽取结构化字段。

可选模块：
- todo (待办事项)：包含"提醒我"、"明天"、"要做"、"别忘了"、"安排"等词
- customer_interaction (客户联系记录)：包含"和XX公司聊"、"XX客户说"、"打电话给XX"等
- transaction (财务交易)：明确包含金额和收/支动词
- project_note (项目笔记)：提到具体项目进度、状态变更
- idea (灵感笔记)：包含"想到"、"灵感"、"突然觉得"、"如果"等
- decision (决策日志)：包含"决定"、"权衡"、"选 A 还是 B"等
- unknown (无法判断)

返回 JSON 严格如下结构：
{
  "target_module": "<上述模块之一>",
  "confidence": <0-1 浮点>,
  "fields": {<键值对，根据目标模块抽取字段>},
  "reason": "<简短理由，10-30字>"
}

每个模块的字段建议：
- todo: {title, due_date(YYYY-MM-DD HH:MM 或 null), priority(low/medium/high/urgent)}
- customer_interaction: {customer_name, subject, content, next_action, next_action_date}
- transaction: {type(income/expense), amount, counterparty, description}
- project_note: {project_name, content}
- idea: {title, content}
- decision: {topic, choice, reasons}

只返回 JSON，不要解释。"""


def transcribe_audio(audio_base64: str, audio_format: str = "webm") -> dict[str, Any]:
    """调 STT 转写音频，保存录音文件。"""
    stt = get_default_stt()
    if stt is None:
        raise RuntimeError("未配置 STT 供应商，请先在 设置 → AI 配置中心 添加")

    audio_bytes = base64.b64decode(audio_base64)
    ts = int(time.time() * 1000)
    audio_path = get_recordings_dir() / f"voice_{ts}.{audio_format}"
    audio_path.write_bytes(audio_bytes)

    result = stt.transcribe(audio_bytes, audio_format=audio_format)

    # 创建 VoiceRecord
    with session_scope() as s:
        record = VoiceRecord(
            audio_path=str(audio_path),
            transcript=result.text,
            duration_seconds=int(result.duration_seconds) if result.duration_seconds else None,
            stt_provider="openai_whisper",  # 简化：可改为从配置读
        )
        s.add(record)
        s.flush()
        return {"text": result.text, "voice_record_id": record.id}


def classify_text(text: str) -> dict[str, Any]:
    """调 LLM 对文本分类 + 抽取字段，返回 {target_module, confidence, fields, reason}。"""
    llm = get_default_llm()
    if llm is None:
        raise RuntimeError("未配置 LLM 供应商，请先在 设置 → AI 配置中心 添加")

    messages = [
        LLMMessage(role="system", content=CLASSIFY_SYSTEM_PROMPT),
        LLMMessage(role="user", content=text),
    ]
    try:
        resp = llm.chat(messages, temperature=0.2, response_format="json")
    except Exception:
        # 某些供应商可能不支持 response_format=json，退回 text
        resp = llm.chat(messages, temperature=0.2)

    try:
        result = json.loads(resp.content)
    except json.JSONDecodeError:
        # 尝试从文本中提取 JSON
        start = resp.content.find("{")
        end = resp.content.rfind("}")
        if start >= 0 and end > start:
            try:
                result = json.loads(resp.content[start:end + 1])
            except json.JSONDecodeError:
                result = {"target_module": "unknown", "confidence": 0, "fields": {}, "reason": "解析失败"}
        else:
            result = {"target_module": "unknown", "confidence": 0, "fields": {}, "reason": "解析失败"}

    return result


def archive_to_module(transcript: str, classification: dict) -> dict:
    """将分类结果写入对应模块，更新 VoiceRecord 引用。"""
    target = classification.get("target_module")
    fields = classification.get("fields") or {}

    entity_type: str | None = None
    entity_id: int | None = None

    if target == "todo":
        payload = {
            "title": fields.get("title") or transcript[:80],
            "priority": fields.get("priority", "medium"),
            "source": "voice",
            "description": transcript,
        }
        if fields.get("due_date"):
            payload["due_date"] = _normalize_datetime(fields["due_date"])
        created = todo_service.create_todo(payload)
        entity_type, entity_id = "todo", created["id"]

    elif target == "customer_interaction":
        customer_name = fields.get("customer_name")
        customer_id = _find_or_create_customer(customer_name) if customer_name else None
        if customer_id:
            payload = {
                "interaction_type": "voice_note",
                "subject": fields.get("subject") or transcript[:60],
                "content": fields.get("content") or transcript,
                "happened_at": datetime.utcnow().isoformat(),
                "next_action": fields.get("next_action"),
                "next_action_date": fields.get("next_action_date"),
                "source": "voice",
            }
            created = customer_service.create_interaction(customer_id, payload)
            entity_type, entity_id = "customer_interaction", created["id"]

    elif target == "transaction":
        tx_type = fields.get("type", "expense")
        amount = fields.get("amount")
        if amount:
            from app.services.finance_service import list_accounts, list_categories
            accounts = list_accounts(book="company")
            categories = list_categories(tx_type)
            if accounts and categories:
                payload = {
                    "type": tx_type,
                    "amount": str(amount),
                    "happened_at": datetime.utcnow().isoformat(),
                    "account_id": accounts[0]["id"],
                    "category_id": categories[0]["id"],
                    "counterparty": fields.get("counterparty"),
                    "description": fields.get("description") or transcript,
                    "source": "voice",
                }
                created = finance_service.create_transaction(payload)
                entity_type, entity_id = "transaction", created["id"]

    # idea / decision / project_note / unknown → 暂存为待办（Phase 5 启用专用模块时再分流）
    if entity_id is None and target in ("idea", "decision", "project_note", "unknown"):
        prefix = {"idea": "💡 灵感", "decision": "🎯 决策", "project_note": "📝 项目笔记", "unknown": "📌 待分类"}.get(target, "📌")
        created = todo_service.create_todo({
            "title": f"{prefix}：{fields.get('title') or fields.get('topic') or transcript[:60]}",
            "description": transcript,
            "priority": "low",
            "source": "voice",
            "tags": [target],
        })
        entity_type, entity_id = "todo", created["id"]

    # 更新 voice_record 的归档信息（找最近一条匹配 transcript）
    with session_scope() as s:
        from sqlalchemy import select
        rec = s.scalars(
            select(VoiceRecord).where(VoiceRecord.transcript == transcript).order_by(VoiceRecord.id.desc()).limit(1)
        ).first()
        if rec:
            rec.classification = classification
            rec.archived_to_entity_type = entity_type
            rec.archived_to_entity_id = entity_id
            rec.archived_at = datetime.utcnow()

    return {"ok": True, "entity_type": entity_type, "entity_id": entity_id}


def _find_or_create_customer(name: str) -> int | None:
    """根据名称模糊查找客户，找不到就创建。"""
    if not name:
        return None
    matches = customer_service.list_customers(search=name)
    if matches:
        return matches[0]["id"]
    created = customer_service.create_customer({"name": name, "pipeline_stage": "lead"})
    return created["id"]


def _normalize_datetime(s: str) -> str:
    """容错处理 YYYY-MM-DD / YYYY-MM-DD HH:MM 等格式。"""
    if not s:
        return s
    s = s.strip()
    if len(s) == 10:  # YYYY-MM-DD
        return s + "T09:00:00"
    if " " in s:
        return s.replace(" ", "T")
    return s
