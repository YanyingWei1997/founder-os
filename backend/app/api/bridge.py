"""Pywebview Bridge API — Vue 端通过 window.pywebview.api.xxx() 调用的所有方法。

设计原则：
- 每个方法接收/返回 JSON 可序列化结构（dict / list / str / int / None）
- 错误统一捕获返回 {"error": "..."} 而不是抛异常（pywebview 异常处理不友好）
- 方法名扁平化，按域名前缀分组（customer_xxx / project_xxx 等）
"""

from __future__ import annotations

import logging
import traceback
from functools import wraps
from typing import Any, Callable

from app.services import (
    ai_assistant_service,
    ai_autocomplete_service,
    ai_credential_service,
    analytics_service,
    asset_service,
    commitment_extractor,
    customer_service,
    dashboard_service,
    finance_service,
    project_service,
    project_type_service,
    prompt_service,
    retrospective_service,
    settings_service,
    time_service,
    todo_service,
    voice_service,
)


logger = logging.getLogger(__name__)


def _safe(fn: Callable) -> Callable:
    """统一异常处理装饰器 — 异常转换为 {"error": ...} 返回。"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # noqa: BLE001
            logger.exception("API call %s failed", fn.__name__)
            return {"error": str(e), "trace": traceback.format_exc()}
    return wrapper


class BridgeApi:
    """所有 JS 可调用的 Python 方法。"""

    # ---- 健康检查 / 调试 ----
    @_safe
    def ping(self) -> dict:
        return {"status": "ok", "message": "Bridge API ready"}

    # ---- Dashboard ----
    @_safe
    def dashboard_stats(self) -> dict:
        return dashboard_service.get_dashboard_stats()

    # ---- Customers ----
    @_safe
    def customer_list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return customer_service.list_customers(**(filters or {}))

    @_safe
    def customer_get(self, customer_id: int) -> dict | None:
        return customer_service.get_customer(customer_id)

    @_safe
    def customer_create(self, data: dict) -> dict:
        return customer_service.create_customer(data)

    @_safe
    def customer_update(self, customer_id: int, data: dict) -> dict | None:
        return customer_service.update_customer(customer_id, data)

    @_safe
    def customer_archive(self, customer_id: int) -> bool:
        return customer_service.archive_customer(customer_id)

    @_safe
    def customer_delete(self, customer_id: int) -> dict:
        return customer_service.delete_customer(customer_id)

    @_safe
    def contact_list(self, customer_id: int) -> list[dict]:
        return customer_service.list_contacts(customer_id)

    @_safe
    def contact_create(self, customer_id: int, data: dict) -> dict:
        return customer_service.create_contact(customer_id, data)

    @_safe
    def interaction_list(self, customer_id: int, limit: int = 50) -> list[dict]:
        return customer_service.list_interactions(customer_id, limit=limit)

    @_safe
    def interaction_create(self, customer_id: int, data: dict) -> dict:
        return customer_service.create_interaction(customer_id, data)

    # ---- Projects ----
    @_safe
    def project_list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return project_service.list_projects(**(filters or {}))

    @_safe
    def project_get(self, project_id: int) -> dict | None:
        return project_service.get_project(project_id)

    @_safe
    def project_create(self, data: dict) -> dict:
        return project_service.create_project(data)

    @_safe
    def project_update(self, project_id: int, data: dict) -> dict | None:
        return project_service.update_project(project_id, data)

    @_safe
    def project_archive(self, project_id: int) -> bool:
        return project_service.archive_project(project_id)

    @_safe
    def milestone_list(self, project_id: int) -> list[dict]:
        return project_service.list_milestones(project_id)

    @_safe
    def milestone_create(self, project_id: int, data: dict) -> dict:
        return project_service.create_milestone(project_id, data)

    @_safe
    def deliverable_list(self, project_id: int) -> list[dict]:
        return project_service.list_deliverables(project_id)

    @_safe
    def deliverable_create(self, project_id: int, data: dict) -> dict:
        return project_service.create_deliverable(project_id, data)

    # ---- Todos ----
    @_safe
    def todo_list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return todo_service.list_todos(**(filters or {}))

    @_safe
    def todo_get(self, todo_id: int) -> dict | None:
        return todo_service.get_todo(todo_id)

    @_safe
    def todo_create(self, data: dict) -> dict:
        return todo_service.create_todo(data)

    @_safe
    def todo_update(self, todo_id: int, data: dict) -> dict | None:
        return todo_service.update_todo(todo_id, data)

    @_safe
    def todo_complete(self, todo_id: int) -> dict | None:
        return todo_service.complete_todo(todo_id)

    @_safe
    def todo_postpone(self, todo_id: int, new_due_date: str | None = None) -> dict | None:
        return todo_service.postpone_todo(todo_id, new_due_date)

    @_safe
    def todo_delete(self, todo_id: int) -> bool:
        return todo_service.delete_todo(todo_id)

    @_safe
    def todo_calendar(self, year: int, month: int) -> dict:
        return todo_service.list_by_calendar(year, month)

    @_safe
    def todo_upcoming(self, days: int = 7) -> dict:
        return todo_service.list_upcoming(days)

    # ---- Finance ----
    @_safe
    def account_list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return finance_service.list_accounts(**(filters or {}))

    @_safe
    def account_create(self, data: dict) -> dict:
        return finance_service.create_account(data)

    @_safe
    def category_list(self, type_: str | None = None) -> list[dict]:
        return finance_service.list_categories(type_=type_)

    @_safe
    def category_create(self, data: dict) -> dict:
        return finance_service.create_category(data)

    @_safe
    def transaction_list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return finance_service.list_transactions(**(filters or {}))

    @_safe
    def transaction_create(self, data: dict) -> dict:
        return finance_service.create_transaction(data)

    @_safe
    def receivable_list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return finance_service.list_receivables(**(filters or {}))

    @_safe
    def receivable_create(self, data: dict) -> dict:
        return finance_service.create_receivable(data)

    @_safe
    def finance_monthly_summary(self, year: int, month: int) -> dict:
        return finance_service.get_monthly_summary(year, month)

    # ---- Settings ----
    @_safe
    def setting_get(self, key: str, default: Any = None) -> Any:
        return settings_service.get_setting(key, default)

    @_safe
    def setting_set(self, key: str, value: Any) -> dict:
        settings_service.set_setting(key, value)
        return {"ok": True}

    @_safe
    def setting_list(self, category: str | None = None) -> list[dict]:
        return settings_service.list_settings(category=category)

    @_safe
    def setting_list_grouped(self) -> list[dict]:
        return settings_service.list_settings_grouped()

    # ---- AI Credentials ----
    @_safe
    def ai_credential_list(self) -> list[dict]:
        return ai_credential_service.list_credentials()

    @_safe
    def ai_credential_create(self, data: dict) -> dict:
        return ai_credential_service.create_credential(data)

    @_safe
    def ai_credential_update(self, credential_id: int, data: dict) -> dict | None:
        return ai_credential_service.update_credential(credential_id, data)

    @_safe
    def ai_credential_delete(self, credential_id: int) -> bool:
        return ai_credential_service.delete_credential(credential_id)

    @_safe
    def ai_credential_test(self, credential_id: int) -> dict:
        return ai_credential_service.test_credential(credential_id)

    @_safe
    def ai_provider_catalog(self) -> dict:
        return ai_credential_service.get_catalog()

    @_safe
    def ai_credential_from_preset(self, preset_key: str, api_key: str) -> dict:
        return ai_credential_service.create_from_preset(preset_key, api_key)

    @_safe
    def ai_credential_from_company(
        self, company_id: str, api_key: str, model: str,
        endpoint: str | None = None, capability: str = "llm",
    ) -> dict:
        return ai_credential_service.create_from_company(
            company_id, api_key, model, endpoint, capability
        )

    # ---- Voice ----
    @_safe
    def voice_transcribe(self, audio_base64: str, audio_format: str = "webm") -> dict:
        return voice_service.transcribe_audio(audio_base64, audio_format)

    @_safe
    def voice_classify(self, text: str) -> dict:
        return voice_service.classify_text(text)

    @_safe
    def voice_archive(self, text: str, classification: dict) -> dict:
        return voice_service.archive_to_module(text, classification)

    # ---- AI Assistant ----
    @_safe
    def ai_assistant_ask(self, question: str, conversation_id: str | None = None) -> dict:
        return ai_assistant_service.ask(question, conversation_id)

    @_safe
    def ai_assistant_history(self, conversation_id: str) -> list[dict]:
        return ai_assistant_service.list_history(conversation_id)

    # ---- AI Autocomplete ----
    @_safe
    def ai_autocomplete(self, entity: str, partial: dict) -> dict:
        return ai_autocomplete_service.suggest_fields(entity, partial)

    # ---- 智能承诺提取 ----
    @_safe
    def ai_extract_commitments(self, text: str, context: dict | None = None) -> dict:
        return commitment_extractor.extract(text, context)

    @_safe
    def ai_commit_todos(self, commitments: list, customer_id: int | None = None) -> list:
        return commitment_extractor.commit_to_todos(commitments, customer_id)

    # ---- Prompt 知识库 ----
    @_safe
    def prompt_list(self, filters: dict | None = None) -> list[dict]:
        return prompt_service.list_prompts(**(filters or {}))

    @_safe
    def prompt_get(self, prompt_id: int) -> dict | None:
        return prompt_service.get_prompt(prompt_id)

    @_safe
    def prompt_create(self, data: dict) -> dict:
        return prompt_service.create_prompt(data)

    @_safe
    def prompt_update(self, prompt_id: int, data: dict) -> dict | None:
        return prompt_service.update_prompt(prompt_id, data)

    @_safe
    def prompt_delete(self, prompt_id: int) -> bool:
        return prompt_service.delete_prompt(prompt_id)

    @_safe
    def prompt_toggle_favorite(self, prompt_id: int) -> dict | None:
        return prompt_service.toggle_favorite(prompt_id)

    @_safe
    def prompt_render(self, prompt_id: int, values: dict) -> dict:
        return prompt_service.render(prompt_id, values)

    @_safe
    def prompt_categories(self) -> list[dict]:
        return prompt_service.get_categories()

    @_safe
    def prompt_category_counts(self) -> dict:
        return prompt_service.category_counts()

    # ---- 项目复盘 ----
    @_safe
    def retro_list(self, project_id: int | None = None) -> list[dict]:
        return retrospective_service.list_retrospectives(project_id)

    @_safe
    def retro_get(self, retro_id: int) -> dict | None:
        return retrospective_service.get_retrospective(retro_id)

    @_safe
    def retro_create(self, data: dict) -> dict:
        return retrospective_service.create_retrospective(data)

    @_safe
    def retro_update(self, retro_id: int, data: dict) -> dict | None:
        return retrospective_service.update_retrospective(retro_id, data)

    @_safe
    def retro_delete(self, retro_id: int) -> bool:
        return retrospective_service.delete_retrospective(retro_id)

    @_safe
    def retro_generate_summary(self, retro_id: int) -> dict:
        return retrospective_service.generate_summary(retro_id)

    # ---- 工具与资源（网址 / Skill / Snippet）----
    @_safe
    def asset_list(self, filters: dict | None = None) -> list[dict]:
        return asset_service.list_assets(**(filters or {}))

    @_safe
    def asset_get(self, asset_id: int) -> dict | None:
        return asset_service.get_asset(asset_id)

    @_safe
    def asset_create(self, data: dict) -> dict:
        return asset_service.create_asset(data)

    @_safe
    def asset_update(self, asset_id: int, data: dict) -> dict | None:
        return asset_service.update_asset(asset_id, data)

    @_safe
    def asset_delete(self, asset_id: int) -> bool:
        return asset_service.delete_asset(asset_id)

    @_safe
    def asset_toggle_favorite(self, asset_id: int) -> dict | None:
        return asset_service.toggle_favorite(asset_id)

    @_safe
    def asset_touch(self, asset_id: int) -> dict | None:
        return asset_service.touch(asset_id)

    @_safe
    def asset_open_url(self, url: str) -> dict:
        return asset_service.open_url(url)

    @_safe
    def asset_categories(self) -> list[dict]:
        return asset_service.get_categories()

    # ---- 项目类型字典 ----
    @_safe
    def project_type_list(self, include_archived: bool = False) -> list[dict]:
        return project_type_service.list_types(include_archived=include_archived)

    @_safe
    def project_type_create(self, data: dict) -> dict:
        return project_type_service.create_type(data)

    @_safe
    def project_type_batch_create(self, text: str) -> dict:
        return project_type_service.batch_create(text)

    @_safe
    def project_type_update(self, type_id: int, data: dict) -> dict | None:
        return project_type_service.update_type(type_id, data)

    @_safe
    def project_type_delete(self, type_id: int) -> dict:
        return project_type_service.delete_type(type_id)

    @_safe
    def project_type_reorder(self, ids_in_order: list) -> bool:
        return project_type_service.reorder_types(ids_in_order)

    # ---- Time Tracking (打卡) ----
    @_safe
    def time_get_active(self) -> dict | None:
        return time_service.get_active_timer()

    @_safe
    def time_start(self, data: dict) -> dict:
        return time_service.start_timer(data)

    @_safe
    def time_stop(self, entry_id: int | None = None) -> dict | None:
        return time_service.stop_timer(entry_id)

    @_safe
    def time_manual_add(self, data: dict) -> dict:
        return time_service.manual_add(data)

    @_safe
    def time_update(self, entry_id: int, data: dict) -> dict | None:
        return time_service.update_entry(entry_id, data)

    @_safe
    def time_delete(self, entry_id: int) -> bool:
        return time_service.delete_entry(entry_id)

    @_safe
    def time_list(self, filters: dict | None = None) -> list[dict]:
        return time_service.list_entries(**(filters or {}))

    @_safe
    def time_summary_today(self) -> dict:
        return time_service.summary_today()

    @_safe
    def time_summary_by_task(self, date_from: str | None = None, date_to: str | None = None) -> list[dict]:
        return time_service.summary_by_task_type(date_from=date_from, date_to=date_to)

    # ---- Analytics (盈利分析) ----
    @_safe
    def analytics_today(self) -> dict:
        return analytics_service.today_kpi()

    @_safe
    def analytics_monthly(self, months: int = 6) -> dict:
        return analytics_service.monthly_series(months)

    @_safe
    def analytics_by_project(self) -> list[dict]:
        return analytics_service.by_project()

    @_safe
    def analytics_cost_structure(self, year: int | None = None, month: int | None = None) -> list[dict]:
        return analytics_service.cost_structure(year, month)
