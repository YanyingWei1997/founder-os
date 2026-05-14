"""智能承诺提取器 — 从任意文本中识别"承诺/约定/交付时间"等可执行待办。

使用场景：
- 客户对话纪要（"我们下周五交付初稿"）
- 会议笔记（"周三前给方案"）
- 邮件内容
- 任何沟通文本
"""

from __future__ import annotations

import json
from datetime import datetime

from app.integrations.llm.base import LLMMessage
from app.integrations.registry import get_default_llm


SYSTEM_PROMPT = """你是一位智能助手，专门从沟通文本中识别"承诺/约定/可执行的待办事项"。

输入：一段沟通文本（客户对话/会议笔记/邮件等）
输出：JSON 数组，每条代表一个待办

每条待办的字段：
{
  "title": "<动词开头的简短标题，10-20字>",
  "due_date": "<YYYY-MM-DD HH:MM 或 YYYY-MM-DD 或 null>",
  "priority": "low|medium|high|urgent",
  "energy_level": "deep|shallow|routine|null",
  "source_text": "<原文中触发此待办的片段>",
  "confidence": <0-1>
}

只提取明确的、可执行的待办，不要把背景信息或讨论变成待办。
特别关注：
- 时间承诺："下周三交付"、"7 月底前完成"、"明天上午发"
- 主动承诺："我来准备"、"我们会更新"、"我负责"
- 客户请求："请发我合同"、"需要看一下报价"

如果没有可提取的待办，返回空数组 []。
只返回 JSON 数组，不要解释。"""


def extract(text: str, context: dict | None = None) -> dict:
    """提取承诺，返回 {commitments: [...], reason: ...}。"""
    llm = get_default_llm()
    if llm is None:
        return {"commitments": [], "reason": "未配置 LLM"}

    if not text or not text.strip():
        return {"commitments": [], "reason": "文本为空"}

    today = datetime.now().strftime("%Y-%m-%d %A")
    user_msg = f"今天是 {today}。\n\n沟通文本：\n{text.strip()}"
    if context:
        ctx_str = json.dumps(context, ensure_ascii=False)
        user_msg += f"\n\n上下文：{ctx_str}"

    try:
        resp = llm.chat(
            [LLMMessage(role="system", content=SYSTEM_PROMPT),
             LLMMessage(role="user", content=user_msg)],
            temperature=0.2,
            response_format="json",
        )
    except Exception:
        resp = llm.chat(
            [LLMMessage(role="system", content=SYSTEM_PROMPT),
             LLMMessage(role="user", content=user_msg)],
            temperature=0.2,
        )

    raw = resp.content.strip()
    commitments = _parse_array(raw)
    return {"commitments": commitments, "model": resp.model}


def _parse_array(raw: str) -> list:
    """容错解析 JSON 数组（即便 LLM 返回了多余说明）。"""
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            # 可能 LLM 包了一层 {"commitments": [...]}
            for k in ("commitments", "todos", "items", "data"):
                if k in data and isinstance(data[k], list):
                    return data[k]
        return []
    except json.JSONDecodeError:
        pass

    # 提取首个 [...] 块
    start = raw.find("[")
    end = raw.rfind("]")
    if start >= 0 and end > start:
        try:
            return json.loads(raw[start:end + 1])
        except json.JSONDecodeError:
            return []
    return []


def commit_to_todos(commitments: list[dict], customer_id: int | None = None) -> list[dict]:
    """将提取出的承诺批量写入 todos 表。返回创建的 todo 列表。"""
    from app.services import todo_service

    created = []
    for c in commitments:
        title = (c.get("title") or "").strip()
        if not title:
            continue
        due_date = c.get("due_date")
        if due_date and len(due_date) == 10:
            due_date = due_date + "T09:00:00"
        if due_date and " " in due_date:
            due_date = due_date.replace(" ", "T", 1)

        todo = todo_service.create_todo({
            "title": title,
            "description": c.get("source_text"),
            "priority": c.get("priority", "medium"),
            "energy_level": c.get("energy_level"),
            "due_date": due_date,
            "customer_id": customer_id,
            "source": "voice" if customer_id else "manual",
        })
        created.append(todo)
    return created
