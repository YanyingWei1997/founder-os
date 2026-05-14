# Founder OS

> A desktop operating system for solo founders & freelancers — manage projects, customers, time, money & knowledge in one place. Powered by your own AI keys.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/Python-3.13+-blue)](https://www.python.org/)
[![Vue 3](https://img.shields.io/badge/Vue-3-42b883)](https://vuejs.org/)
[![macOS](https://img.shields.io/badge/Platform-macOS-lightgrey)](https://www.apple.com/macos/)

中文 README · 英文版以 GitHub Topics 描述代替

---

## ✨ 它能做什么

**所有数据本地存储**（SQLite），**所有 AI 调用都用你自己的 Key**。完全私有、完全可控。

### 💼 核心模块

| 模块 | 功能要点 |
|------|---------|
| 🏠 **仪表盘** | 今日打卡 + 实时盈亏 + 月度目标圆环 + 项目列表 + 7 日待办 |
| 📁 **项目 & 客户** | 项目卡片网格 / 列表双视图，客户档案嵌入项目编辑，业务分类**完全自定义**（支持空格 / 逗号 / 分号 / 换行批量创建） |
| ✓ **待办事项** | 看板视图，按状态分列；GTD 上下文标签（@home/@computer 等）；精力等级（深度/浅度/杂事） |
| ⏱ **打卡 / 工时** | 实时计时器，多任务类型，按天 / 类型工时统计 |
| 📊 **盈利分析** | **每小时盈利** = (收入 − 支出) ÷ 工时；月度趋势柱状图；项目时薪排行；成本结构饼图 |
| 💰 **财务管理** | 公私分账（多账本），4 张子表（账户/分类/交易/应收应付），可抵扣标记，本月预算 |
| 📚 **知识库** | 提示词库（占位符 `{变量}`）/ 工具与资源（网址/Skill/片段）/ 项目复盘（AI 总结） |
| 🤖 **AI 能力平台** | 10 家 LLM 供应商可插拔，语音录入 + LLM 智能归档，AI 助手对话面板，智能补全 |

### 🎤 智能语音录入

按 `⌘+⇧+V` 录音 → STT 转写 → LLM 智能分类 → 自动归档到对应模块（待办 / 客户记录 / 财务 / 灵感 / 决策日志）。

按置信度分级：>85% 自动归档；60-85% 弹预览；<60% 询问用户。

### 🚀 支持的 AI 供应商

| 类型 | 供应商 |
|------|--------|
| **LLM** | OpenAI · Anthropic Claude · DeepSeek · MiniMax · 智谱 GLM · Moonshot Kimi · 阿里通义 · 火山豆包 · 本地 Ollama · 自定义 OpenAI 兼容 |
| **STT** | OpenAI Whisper |

模型可自由选择或输入，避免厂商升级后写死的版本失效。

---

## 🏗 架构

```mermaid
graph TD
    subgraph macOS["macOS 桌面 App"]
        subgraph Webview["WKWebView"]
            Vue["Vue 3 + Element Plus + ECharts"]
        end
        Python["Python 主进程<br/>SQLAlchemy / 加密 / pyobjc 集成"]
        Vue -- "JS Bridge<br/>(同进程零开销)" --> Python
    end
    Python --> SQLite[("SQLite<br/>~/Library/.../data")]
    Python --> Vault[("加密金库<br/>master.key + AES-256")]
    Python -.HTTPS.-> AI["AI 供应商<br/>OpenAI / Claude / DeepSeek / ..."]
```

**单进程设计**：Vue 通过 pywebview JS Bridge 直接调 Python 函数，无 HTTP / 无端口 / 无 IPC 同步问题。

---

## 🛠 技术栈

| 层级 | 选型 |
|------|------|
| 桌面壳 | [Pywebview](https://pywebview.flowrl.com/) (macOS WKWebView，无 Chromium) |
| 前端 | Vue 3 · Vite · Element Plus · ECharts · Pinia · Vue Router |
| 后端 | Python 3.13 · SQLAlchemy 2 · Alembic · Pydantic · httpx · cryptography |
| 数据库 | SQLite + WAL |
| macOS 集成 | pyobjc (Cocoa / 通知中心 / 全局快捷键) |
| 包管理 | uv (Python) · npm (前端) |
| 打包 | py2app → `.app` |

---

## 🚀 快速开始

### 前置要求

- macOS 12+（验证过 14 / 15）
- Python 3.13+（由 [uv](https://docs.astral.sh/uv/) 自动管理）
- Node.js 20+

### 安装 & 启动

```bash
# 后端依赖
cd backend
uv sync

# 前端依赖
cd ../frontend
npm install
npm run build              # 编译前端到 frontend/dist

# 启动桌面 App
cd ../backend
uv run python main.py
```

弹出 1280×800 窗口，左侧 7 个菜单。首次启动会自动初始化数据库并创建默认数据。

### 开发模式（前端热更新）

```bash
# 终端 1
cd frontend && npm run dev          # Vite 开发服务器 :5173

# 终端 2
cd backend && uv run python main.py --dev   # pywebview 连到 Vite
```

---

## ⌨️ 快捷键

| 快捷键 | 动作 |
|--------|------|
| `⌘ 1-7` | 切换菜单（仪表盘 / 项目 / 待办 / 打卡 / 分析 / 财务 / 知识库） |
| `⌘ ,` | 打开设置（macOS 标准） |
| `⌘ K` | 聚焦全局搜索 |
| `⌘ N` | 快添加菜单 |
| `⌘ J` | 切换 AI 助手抽屉 |
| `⌘ ⇧ V` | 语音录入 |

加上右下角浮动 💰 按钮（每页都可见）"记一笔 / 语音 / 快添加"。

---

## 🗂 项目结构

```text
founder-os/
├── backend/
│   ├── app/
│   │   ├── api/              # Pywebview JS Bridge
│   │   ├── core/             # config / database / paths / crypto / bootstrap
│   │   ├── models/           # SQLAlchemy 模型（17 张表）
│   │   ├── services/         # 业务服务层
│   │   └── integrations/     # LLM / STT 适配器
│   ├── alembic/              # 数据库迁移
│   ├── main.py               # 桌面 App 入口
│   └── pyproject.toml
├── frontend/
│   └── src/
│       ├── api/bridge.js     # Bridge API 客户端
│       ├── views/            # 8 个主页面
│       ├── components/       # 可复用组件
│       └── router/
├── data/                     # 运行时数据（被 .gitignore）
├── LICENSE
├── QUICKSTART.md
└── README.md
```

---

## 🔐 隐私 & 数据所有权

- **所有数据存本地** `~/Library/Application Support/<您命名的公司>/`
- **所有 AI 调用**走您自己配置的 Key，不经过任何第三方服务器
- **API Key 加密存储** — AES-256 + 主密钥本地文件（权限 0600）
- **代码完全开源**，可审计

---

## 🎨 高度可定制

- 公司名 / Logo 字 / 工作台名称 / 用户头像 — 全部可在设置里实时编辑
- 状态栏 12 种可爱预设 + 自定义（"☕ 休息一下" / "🚀 冲刺中"）
- 业务分类（项目类型）完全用户管理，支持批量创建
- 财务分类可定制（含可抵扣标记）
- AI 模型可下拉选择 + 自定义输入

---

## 📦 数据模型

17 张表，覆盖业务全链路：

| 域 | 表 |
|---|---|
| 客户 | `customers` · `contacts` · `customer_interactions` |
| 项目 | `projects` · `project_milestones` · `project_deliverables` · `project_retrospectives` · `project_types` |
| 待办 | `todos` |
| 工时 | `time_entries` |
| 财务 | `accounts` · `categories` · `transactions` · `receivables_payables` |
| AI | `api_credentials` · `voice_records` · `ai_messages` |
| 知识 | `prompts` · `assets` |
| 系统 | `settings` · `audit_log` |

---

## 🗺 路线图

- [x] Phase 1 — 核心 CRUD（项目 / 客户 / 待办 / 财务）
- [x] Phase 2 — 仪表盘 / 打卡 / 盈利分析
- [x] Phase 3 — AI 能力平台（10 家供应商 / 语音 / 助手）
- [x] Phase 4 — 知识库（Prompts / 复盘 / 工具资源）
- [ ] Phase 5 — `.app` 打包 & 公证
- [ ] Phase 6 — 菜单栏小图标（实时显示当日盈亏）
- [ ] Phase 7 — 提醒通知中心（macOS 原生通知）
- [ ] Phase 8 — iCloud 同步（可选）

---

## 📄 许可

[MIT License](LICENSE) — 可自由使用、修改、商用。

---

## 🤝 贡献

欢迎 Issue / PR。具体业务专属的提示词、行业模板等，建议通过应用内 UI 添加，不要提交到默认模板里。

---

**Built with [Claude Code](https://claude.com/claude-code) · Made for solo builders who like to own their stack.**
