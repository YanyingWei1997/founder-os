"""AI 字段补全 — 用户填了一个字段后建议其他字段。"""

from __future__ import annotations

import json

from app.integrations.llm.base import LLMMessage
from app.integrations.registry import get_default_llm


SYSTEM_PROMPT = """你是一位个人公司管理系统的字段补全助手。
用户在录入表单时只填了部分字段，你需要根据已填字段推断其他字段。

返回 JSON 严格如下：
{
  "suggestions": {<字段名>: <建议值>},
  "reason": "<简短理由>"
}

如果信息不足以推断，返回 {"suggestions": {}, "reason": "信息不足"}。
只返回 JSON，不要解释。"""


ENTITY_HINTS = {
    "customer": "客户表字段：name, short_name, type(company/individual), industry, size(personal/small/medium/large), website, address, pipeline_stage(lead/qualified/negotiating/won/active/dormant/lost), source, importance_level(A/B/C)",
    "project": "项目表字段：name, project_type(用户自定义), status(draft/active/paused/done), priority(low/medium/high/urgent), contract_amount(数字), estimated_cost, payment_terms, acquisition_channel",
    "todo": "待办表字段：title, priority(low/medium/high/urgent), energy_level(deep/shallow/routine), context(@home/@computer/@phone), estimated_minutes(数字), due_date(YYYY-MM-DDTHH:mm:ss)",
    "transaction": "交易表字段：type(income/expense), amount(数字), description, counterparty, reference_number, tax_amount, tax_rate, is_reimbursable(布尔)",
}


def suggest_fields(entity: str, partial: dict) -> dict:
    llm = get_default_llm()
    if llm is None:
        return {"suggestions": {}, "reason": "未配置 LLM"}

    hint = ENTITY_HINTS.get(entity, "")
    user_msg = (
        f"实体类型：{entity}\n字段说明：{hint}\n\n"
        f"已填字段：\n{json.dumps(partial, ensure_ascii=False, indent=2)}\n\n"
        "请补全其他字段。"
    )
    try:
        resp = llm.chat(
            [LLMMessage(role="system", content=SYSTEM_PROMPT),
             LLMMessage(role="user", content=user_msg)],
            temperature=0.3,
            response_format="json",
        )
    except Exception:
        resp = llm.chat(
            [LLMMessage(role="system", content=SYSTEM_PROMPT),
             LLMMessage(role="user", content=user_msg)],
            temperature=0.3,
        )

    try:
        return json.loads(resp.content)
    except json.JSONDecodeError:
        start = resp.content.find("{")
        end = resp.content.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(resp.content[start:end + 1])
            except json.JSONDecodeError:
                pass
        return {"suggestions": {}, "reason": "解析失败"}
