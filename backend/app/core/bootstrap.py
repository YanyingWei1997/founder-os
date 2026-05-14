"""首次运行初始化 — 写入预置分类、默认账户、settings 默认值。"""

from __future__ import annotations

import json
from decimal import Decimal

from sqlalchemy import select

from app.core.config import CONFIG
from app.core.database import session_scope
from app.models import Account, Asset, Category, Prompt, Setting


# 设置分类的中文显示名（前端按这个分组）
SETTING_CATEGORY_LABELS = {
    "system": "系统",
    "finance": "财务",
    "reminder": "提醒",
    "voice": "语音识别",
    "customer": "客户",
    "ui": "界面",
    "ai": "AI 能力",
}


# 配置项：(key, default, label_zh, category, value_type, description_zh)
DEFAULT_SETTINGS = [
    # system
    ("schema_version", CONFIG.schema_version, "数据库版本", "system", "string", "数据库 schema 版本号"),
    ("first_run_completed", False, "已完成初始化", "system", "boolean", "是否完成首次运行向导"),
    ("backup_frequency_hours", 24, "自动备份频率（小时）", "system", "number", "多少小时自动备份一次数据库"),
    ("last_backup_at", None, "上次备份时间", "system", "string", "最近一次自动备份的时间戳"),

    # finance
    ("default_currency", "CNY", "默认币种", "finance", "string", "默认使用的货币代码（ISO 4217）"),

    # reminder
    ("default_reminder_time", "09:00", "默认提醒时间", "reminder", "string", "当日待办的默认提醒时间（HH:MM）"),

    # voice
    ("voice_global_hotkey", "Cmd+Shift+V", "全局语音快捷键", "voice", "string", "录音的全局快捷键"),
    ("voice_recording_retention_days", 30, "录音保留天数", "voice", "number", "录音文件保留天数（0=永久保留）"),
    ("voice_auto_classify_threshold", 0.85, "自动归档置信度阈值", "voice", "number", "LLM 归档置信度 ≥ 该值时自动入库（0-1）"),
    ("voice_confirm_threshold", 0.60, "确认归档置信度阈值", "voice", "number", "LLM 归档置信度 ≥ 该值时弹出确认；低于则询问用户（0-1）"),

    # customer
    ("dormant_default_days", 60, "客户沉睡默认天数", "customer", "number", "客户多少天未联系判定为沉睡"),

    # ui
    ("company_name_zh", "公司管理", "公司名称（中文）", "ui", "string", "左侧栏显示的中文公司名（建议 2-5 字）"),
    ("company_name_en", "CompanyOS", "公司名称（英文）", "ui", "string", "左侧栏显示的英文 / 拼音（小字副标题）"),
    ("company_logo_char", "公", "Logo 字符", "ui", "string", "侧边栏左上角 Logo 上的单字符"),
    ("workbench_name", "你的工作台", "工作台名称", "ui", "string", "侧边栏底部卡片的主标题"),
    ("workbench_subtitle", "个人企业版", "工作台副标题", "ui", "string", "侧边栏底部卡片的小字副标题"),
    ("workbench_avatar_char", "Y", "工作台头像字符", "ui", "string", "侧边栏底部用户头像上的字符"),
    ("user_status_emoji", "🌟", "当前状态 emoji", "ui", "string", "侧边栏显示的状态 emoji"),
    ("user_status_label", "努力工作中", "当前状态文字", "ui", "string", "侧边栏显示的状态文字"),
    ("ui_theme", "light", "界面主题", "ui", "string", "light（浅色）/ dark（深色）/ auto（跟随系统）"),
    ("ui_primary_color", "#409eff", "主题色", "ui", "string", "界面主色调（十六进制）"),

    # ai (Phase 2 启用)
    ("ai_default_llm", None, "默认 LLM 供应商", "ai", "string", "默认使用哪家 LLM（在 AI 配置中心配置）"),
    ("ai_default_stt", None, "默认 STT 供应商", "ai", "string", "默认使用哪家语音识别"),
    ("ai_assistant_enabled", True, "启用 AI 助手", "ai", "boolean", "是否在右上角显示 AI 助手按钮"),
]


DEFAULT_CATEGORIES_INCOME = [
    ("服务费", False),
    ("项目尾款", False),
    ("咨询费", False),
    ("版税", False),
    ("其他收入", False),
]

DEFAULT_CATEGORIES_EXPENSE = [
    ("AI 订阅", True),
    ("SaaS 工具", True),
    ("服务器域名", True),
    ("差旅", True),
    ("办公支出", True),
    ("设备", True),
    ("学习培训", True),
    ("税费", False),
    ("其他支出", False),
]

DEFAULT_ACCOUNTS = [
    {
        "name": "公司现金",
        "type": "cash",
        "book": "company",
        "currency": "CNY",
        "initial_balance": Decimal("0"),
        "current_balance": Decimal("0"),
    },
    {
        "name": "个人现金",
        "type": "cash",
        "book": "personal",
        "currency": "CNY",
        "initial_balance": Decimal("0"),
        "current_balance": Decimal("0"),
    },
]


def _upsert_setting(session, key, value, label, category, value_type, description):
    stmt = select(Setting).where(Setting.key == key)
    existing = session.scalar(stmt)
    if existing is not None:
        # 已存在 — 只更新 label / category / description / value_type（保留用户的 value）
        existing.label = label
        existing.category = category
        existing.value_type = value_type
        existing.description = description
        return
    session.add(
        Setting(
            key=key,
            value=json.dumps(value, ensure_ascii=False),
            label=label,
            category=category,
            value_type=value_type,
            description=description,
        )
    )


LEGACY_SETTING_KEYS_TO_REMOVE = {"onboarding_state", "master_password_hash"}


def bootstrap_initial_data() -> None:
    """启动时调用 — 幂等，已初始化的不会重复写入。"""
    with session_scope() as s:
        # 0. 清理旧版遗留的无 label 设置项
        for key in LEGACY_SETTING_KEYS_TO_REMOVE:
            legacy = s.scalar(select(Setting).where(Setting.key == key))
            if legacy is not None:
                s.delete(legacy)

        # 1. settings 默认值
        for key, value, label, category, value_type, desc in DEFAULT_SETTINGS:
            _upsert_setting(s, key, value, label, category, value_type, desc)

        # 2. 预置分类
        existing_cat = s.scalar(select(Category).limit(1))
        if existing_cat is None:
            for sort_order, (name, deductible) in enumerate(DEFAULT_CATEGORIES_INCOME):
                s.add(Category(name=name, type="income", deductible=deductible, sort_order=sort_order))
            for sort_order, (name, deductible) in enumerate(DEFAULT_CATEGORIES_EXPENSE):
                s.add(Category(name=name, type="expense", deductible=deductible, sort_order=sort_order))

        # 3. 默认账户
        existing_account = s.scalar(select(Account).limit(1))
        if existing_account is None:
            for acc_data in DEFAULT_ACCOUNTS:
                s.add(Account(**acc_data))

        # 4. 预置 prompts（通用模板）
        existing_prompt = s.scalar(select(Prompt).where(Prompt.is_builtin.is_(True)).limit(1))
        if existing_prompt is None:
            from app.services.prompt_service import _extract_variables
            for data in DEFAULT_PROMPTS:
                variables = _extract_variables(data.get("content", ""))
                s.add(Prompt(**data, is_builtin=True, variables=variables))

        # 5. 预置 assets（网址 + Skill）
        existing_asset = s.scalar(select(Asset).where(Asset.is_builtin.is_(True)).limit(1))
        if existing_asset is None:
            for data in DEFAULT_ASSETS:
                s.add(Asset(**data, is_builtin=True))


# ===== 预置提示词（保留学术/写作场景常用模板）=====
# 提示：这些是常见的通用学术写作场景，覆盖大多数研究/咨询业务。
# 具体业务专属的提示词建议在应用内通过 UI 添加，不写死在源码里。
DEFAULT_PROMPTS = [
    {
        "title": "周复盘",
        "description": "本周工作回顾 + 下周计划",
        "category": "learning",
        "tags": ["复盘", "周报"],
        "content": (
            "请基于以下信息生成本周复盘：\n\n"
            "本周完成：\n{本周完成}\n\n"
            "遇到的问题：\n{遇到的问题}\n\n"
            "请输出：\n"
            "① 本周高光时刻（2-3 件）\n"
            "② 没做好的事 + 原因分析\n"
            "③ 关键收获\n"
            "④ 下周 3 个优先级\n"
            "⑤ 心情打分（1-5）"
        ),
    },
    {
        "title": "邮件改稿",
        "description": "把口语化邮件改成专业版",
        "category": "writing",
        "tags": ["邮件", "润色"],
        "content": (
            "请把以下邮件改写为更专业、礼貌的版本，保持核心信息不变：\n\n"
            "原始邮件：\n{原始邮件}\n\n"
            "要求：\n"
            "- 语气得体、不卑不亢\n"
            "- 主题明确、段落清晰\n"
            "- 必要时调整段落顺序"
        ),
    },
    {
        "title": "会议纪要整理",
        "description": "从零散记录整理成结构化纪要",
        "category": "writing",
        "tags": ["会议", "纪要"],
        "content": (
            "请把下面会议中零散的记录整理成结构化纪要：\n\n"
            "原始记录：\n{原始记录}\n\n"
            "请按以下结构输出：\n"
            "① 会议主题\n"
            "② 参会人员\n"
            "③ 关键决议（要点 + 责任人 + 截止时间）\n"
            "④ 待办事项\n"
            "⑤ 下次会议安排"
        ),
    },
    {
        "title": "学术摘要润色",
        "description": "把粗糙摘要润色成学术规范版本",
        "category": "writing",
        "tags": ["润色", "摘要"],
        "content": (
            "请把下面的摘要润色为符合学术规范的版本：\n\n"
            "要求：\n"
            "- 严谨、客观，避免口语化表达\n"
            "- 包含研究背景、问题、方法、发现、贡献 5 要素\n"
            "- 控制在 250-300 字\n"
            "- 避免出现「本文」「我们」开头\n\n"
            "原始摘要：\n{原始摘要}"
        ),
    },
    {
        "title": "文本逐段批注",
        "description": "对文章段落逐句给修改批注",
        "category": "review",
        "tags": ["批注", "修改"],
        "content": (
            "请对以下段落逐句给出批注，作为审稿建议：\n\n"
            "审稿标准：\n"
            "- 论证逻辑是否清晰\n"
            "- 论据是否充分\n"
            "- 措辞是否准确（避免「显然」「众所周知」等模糊表述）\n"
            "- 句式是否冗长（建议拆分）\n"
            "- 标点符号是否规范\n\n"
            "段落内容：\n{段落内容}\n\n"
            "输出格式：每句话单独一行，附【】内的批注。"
        ),
    },
    {
        "title": "客户首次咨询回复",
        "description": "新客户首次咨询时的标准回复模板",
        "category": "client",
        "tags": ["客户沟通", "新客户"],
        "content": (
            "你好 {客户姓名}！\n\n"
            "非常感谢您的咨询。基于您的需求（{需求描述}），"
            "我可以为您提供以下服务：\n\n"
            "1. {服务内容}\n"
            "2. 时间安排：{时间安排}\n"
            "3. 费用：{费用范围}\n\n"
            "合作流程：\n"
            "① 需求确认 → ② 签订协议 → ③ 阶段交付 → ④ 验收\n\n"
            "如希望进一步沟通，可以约个时间详细聊聊。"
        ),
    },
    {
        "title": "项目报价拆解",
        "description": "把整体报价拆成清晰的服务明细",
        "category": "finance",
        "tags": ["报价", "客户"],
        "content": (
            "请把以下服务报价做成可发给客户的明细：\n\n"
            "客户需求：{客户需求描述}\n"
            "总报价：{总报价}\n"
            "周期：{周期}\n\n"
            "请输出：\n"
            "① 服务条目（每条说明工作内容、估时和价格）\n"
            "② 阶段付款建议（如 30% 预付 / 40% 中期 / 30% 验收）\n"
            "③ 不包含的内容（防止后期争议）\n"
            "④ 备注"
        ),
    },
    {
        "title": "工作汇报",
        "description": "把进度信息整理成对外汇报口径",
        "category": "writing",
        "tags": ["汇报", "进度"],
        "content": (
            "请把以下进度信息整理成简洁的对外汇报：\n\n"
            "项目：{项目名}\n"
            "当前阶段：{当前阶段}\n"
            "已完成：\n{已完成}\n\n"
            "请按以下结构输出：\n"
            "① 一句话概况\n"
            "② 关键成果（2-3 条）\n"
            "③ 风险与问题\n"
            "④ 下一步计划\n"
            "⑤ 需要支持/决策"
        ),
    },
]


# ===== 通用预置 assets（任何业务都用得到的工具）=====
# 提示：行业专属的工具/网址建议通过 UI 添加。
DEFAULT_ASSETS = [
    # AI 工具
    {"type": "link", "title": "Claude.ai", "url": "https://claude.ai/",
     "description": "Anthropic 官方网页版", "icon": "🤖", "category": "ai"},
    {"type": "link", "title": "ChatGPT", "url": "https://chatgpt.com/",
     "description": "OpenAI 网页版", "icon": "💬", "category": "ai"},
    {"type": "link", "title": "DeepSeek", "url": "https://chat.deepseek.com/",
     "description": "国产开源大模型", "icon": "🐋", "category": "ai"},
    {"type": "link", "title": "Kimi", "url": "https://kimi.com/",
     "description": "Moonshot 长上下文", "icon": "🌙", "category": "ai"},
    {"type": "link", "title": "智谱清言", "url": "https://chatglm.cn/",
     "description": "智谱 GLM 网页版", "icon": "📘", "category": "ai"},
    # AI 工具
    {"type": "link", "title": "Claude.ai", "url": "https://claude.ai/",
     "description": "Anthropic 官方网页版", "icon": "🤖", "category": "ai"},
    {"type": "link", "title": "ChatGPT", "url": "https://chatgpt.com/",
     "description": "OpenAI 网页版", "icon": "💬", "category": "ai"},
    {"type": "link", "title": "DeepSeek", "url": "https://chat.deepseek.com/",
     "description": "国产开源大模型", "icon": "🐋", "category": "ai"},
    {"type": "link", "title": "Kimi", "url": "https://kimi.com/",
     "description": "Moonshot 长上下文", "icon": "🌙", "category": "ai"},
    # 通用搜索
    {"type": "link", "title": "Google", "url": "https://www.google.com/",
     "description": "通用搜索引擎", "icon": "🔍", "category": "academic"},
    # 写作 / 翻译
    {"type": "link", "title": "DeepL 翻译", "url": "https://www.deepl.com/translator",
     "description": "高质量翻译工具", "icon": "🌐", "category": "writing"},
    # 通用工作流
    {"type": "skill", "title": "客户首谈通用流程",
     "description": "首次咨询的 4 段对话框架",
     "category": "workflow", "icon": "💬",
     "content": (
         "## 开场（2 分钟）\n"
         "- 自我介绍 + 业务范围\n"
         "- 询问对方背景\n\n"
         "## 需求挖掘（5 分钟）\n"
         "- 当前状况 / 目标\n"
         "- 最大困难\n"
         "- 时间预期\n\n"
         "## 方案介绍（3 分钟）\n"
         "- 推荐对应服务\n"
         "- 报价区间\n"
         "- 我们的优势\n\n"
         "## 收尾（2 分钟）\n"
         "- 答疑\n"
         "- 约定下次沟通\n"
         "- 留联系方式"
     )},
    # 通用模板片段
    {"type": "snippet", "title": "客户付款催收（友好版）",
     "description": "应收账款友好催收模板",
     "category": "template", "icon": "💰",
     "content": (
         "尊敬的 {客户姓名}：\n\n"
         "您好！希望您一切顺利。\n\n"
         "想跟您确认一下，我们 {项目名} 项目第 {阶段} 阶段的款项 ¥{金额} "
         "原定于 {应付日期} 支付，目前还没有收到。"
         "可能是工作太忙忘记了，方便的话麻烦您今天处理一下，谢谢！\n\n"
         "如果有任何问题，请随时联系我。\n\n"
         "祝好。"
     )},
    {"type": "snippet", "title": "项目交付验收邮件",
     "description": "向客户发送最终交付的模板",
     "category": "template", "icon": "📨",
     "content": (
         "{客户姓名}，您好：\n\n"
         "「{项目名}」已按约定全部完成，附件包含：\n"
         "1. {交付物 1}\n"
         "2. {交付物 2}\n"
         "3. ...\n\n"
         "如有任何修改意见，请在 {验收期} 内反馈，我们会及时调整。\n"
         "如确认无误，请回复一下，方便我们结项归档。\n\n"
         "感谢这段时间的信任 🙏"
     )},
]
