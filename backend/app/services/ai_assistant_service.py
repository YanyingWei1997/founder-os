"""AI 助手对话服务 — 把数据库摘要喂给 LLM 回答用户问题。"""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from sqlalchemy import select

from app.core.database import session_scope
from app.integrations.llm.base import LLMMessage
from app.integrations.registry import get_default_llm
from app.models import AiMessage
from app.services.dashboard_service import get_dashboard_stats


ASSISTANT_SYSTEM_PROMPT = """你是用户个人公司管理系统的智能助手。

回答原则：
1. 用简洁的中文回答（除非用户问英文）
2. 基于下方提供的「数据库摘要」回答，不要编造数字
3. 如果数据不足，直接说"暂无相关数据"
4. 给出可执行的建议，必要时引用具体客户/项目/金额
5. 字数控制在 200 字以内，关键信息加粗

数据库摘要会随每个问题一起提供。"""


def _context_snapshot() -> str:
    """生成数据库摘要塞给 LLM。"""
    stats = get_dashboard_stats()
    return json.dumps({
        "当前日期": datetime.now().strftime("%Y-%m-%d"),
        "本月收入": stats["month_income"],
        "本月支出": stats["month_expense"],
        "本月利润": stats["month_profit"],
        "待收款总额": stats["receivable_pending"],
        "进行中项目数": stats["active_projects"],
        "客户总数": stats["total_customers"],
        "未完成待办数": stats["pending_todos"],
        "今日待办数": stats["today_due_todos"],
        "逾期待办数": stats["overdue_todos"],
    }, ensure_ascii=False)


def ask(question: str, conversation_id: str | None = None) -> dict:
    llm = get_default_llm()
    if llm is None:
        raise RuntimeError("未配置 LLM 供应商，请先在 设置 → AI 配置中心 添加")

    conv_id = conversation_id or str(uuid.uuid4())

    # 加载该 conversation 的历史
    history: list[LLMMessage] = [
        LLMMessage(role="system", content=ASSISTANT_SYSTEM_PROMPT + "\n\n数据库摘要：\n" + _context_snapshot())
    ]

    with session_scope() as s:
        past = s.scalars(
            select(AiMessage)
            .where(AiMessage.conversation_id == conv_id)
            .order_by(AiMessage.created_at)
            .limit(20)
        ).all()
        for m in past:
            history.append(LLMMessage(role=m.role, content=m.content))

    history.append(LLMMessage(role="user", content=question))

    resp = llm.chat(history, temperature=0.5)

    # 持久化
    with session_scope() as s:
        s.add(AiMessage(conversation_id=conv_id, role="user", content=question))
        s.add(AiMessage(
            conversation_id=conv_id,
            role="assistant",
            content=resp.content,
            metadata_json={
                "model": resp.model,
                "prompt_tokens": resp.prompt_tokens,
                "completion_tokens": resp.completion_tokens,
            },
        ))

    return {"conversation_id": conv_id, "reply": resp.content, "model": resp.model}


def list_history(conversation_id: str, limit: int = 50) -> list[dict]:
    if not conversation_id:
        return []
    with session_scope() as s:
        rows = s.scalars(
            select(AiMessage)
            .where(AiMessage.conversation_id == conversation_id)
            .order_by(AiMessage.created_at)
            .limit(limit)
        ).all()
        return [
            {"role": r.role, "content": r.content, "created_at": r.created_at.isoformat()}
            for r in rows
        ]
