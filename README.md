# 公司管理系统

个人公司管理系统 — 项目、客户、待办、财务、订阅、语音速记一站式解决方案。

## 技术栈

- **桌面壳**：Pywebview（基于 macOS WKWebView，单进程）
- **前端**：Vue 3 + Vite + Element Plus + ECharts + Pinia + Vue Router
- **后端**：Python 3.11+ + SQLAlchemy + Alembic
- **数据库**：SQLite
- **加密**：cryptography（AES-256）+ macOS Keychain
- **包管理**：uv（Python）/ npm（前端）
- **打包**：py2app → `.app`

## 目录结构

```text
公司管理系统/
├── backend/        # Python 后端（SQLAlchemy + Pywebview API）
├── frontend/       # Vue 3 前端（编译产物嵌入到 Pywebview）
├── data/           # 开发期数据（被 .gitignore）
├── docs/           # 文档
├── plan/           # 规划文档
└── README.md
```

## 开发

```bash
# 后端
cd backend
uv sync
uv run python main.py          # 启动桌面 App（开发模式）

# 前端
cd frontend
npm install
npm run dev                    # 前端开发服务器（热更新）

# 打包成 .app
cd backend
uv run python setup.py py2app
```

## 运行时数据位置

- 开发期：`./data/`
- 打包后：`~/Library/Application Support/公司管理系统/`

## 规划文档

- `plan/01-系统规划方案.md` — 整体方案（v3.0）
- `plan/02-字段清单.md` — 数据库字段清单（v1.1）
