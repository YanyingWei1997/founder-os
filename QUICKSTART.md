# 快速启动指南

## 系统要求

- macOS 11+（验证过 14+）
- Python 3.13+（已通过 `uv` 管理）
- Node.js 20+ / npm 10+

## 首次启动

### 1. 后端依赖（已完成，仅供参考）

```bash
cd backend
uv sync
```

### 2. 前端依赖（已完成，仅供参考）

```bash
cd frontend
npm install
```

### 3. 启动应用

有两种模式：

#### 生产模式（推荐先试这个）

```bash
# 1. 编译前端（首次或修改前端后）
cd frontend
npm run build

# 2. 启动桌面 App
cd ../backend
uv run python main.py
```

会弹出 1280×800 的窗口，左侧导航：仪表盘 / 客户管理 / 项目管理 / 待办事项 / 财务管理 / 设置。

#### 开发模式（前端热更新）

```bash
# 终端 1：启动 Vite 开发服务器
cd frontend
npm run dev

# 终端 2：启动 pywebview，连到 Vite
cd backend
uv run python main.py --dev
```

修改 Vue 文件会自动热更新；修改 Python 需要重启 main.py。

## 数据位置

- **开发期**：`./data/company_mgmt.db`（SQLite，可用 Datagrip / TablePlus 直接打开）
- **打包后**：`~/Library/Application Support/公司管理系统/`

## 已实现功能（Phase 1 MVP）

✅ **客户管理**：新建/编辑/归档客户，6 类销售阶段，A/B/C 重要性分级，完整开票信息字段

✅ **项目管理**：新建项目，自动编号 `P-2026-001`，关联客户，6 种项目类型，进度滑块

✅ **待办事项**：看板视图按状态分列，GTD 上下文标签，精力等级（深度/浅度/杂事），关联项目

✅ **财务管理**：4 个 Tab
- 交易流水（收入/支出/转账，关联客户/项目/分类）
- 账户（公司/个人分账，5 种账户类型）
- 收支分类（14 个预置分类，标记可抵扣）
- 应收应付台账（自动状态机）

✅ **仪表盘**：8 个统计卡片（本月收支/利润、待收款、项目数、待办数等）

✅ **设置**：14 个运行时配置项（含语音预留、备份频率、UI 主题等）

## 已就绪但 Phase 1 不开放的能力

- **数据库 13 张表全部创建**，包括语音、复盘等后续模块的字段预留外键
- **审计日志（audit_log）** 表就绪，Phase 2 可加自动写入触发器
- **公私分账** 字段已生效，每笔交易自动归属公司账本或个人账本

## 常见问题

### 启动报错"前端编译产物不存在"

执行 `cd frontend && npm run build`。

### 首次启动 macOS 弹出"开发者无法验证"

```bash
xattr -d com.apple.quarantine /path/to/公司管理系统.app
```

或：右键 .app → 打开 → 弹窗里再点"打开"。

### 修改 SQLAlchemy 模型后需要迁移

```bash
cd backend
uv run alembic revision --autogenerate -m "描述变更"
uv run alembic upgrade head
```

### 重置数据库

```bash
rm data/company_mgmt.db
uv run python main.py   # 会自动重新创建
```

## 项目结构

```text
公司管理系统/
├── backend/
│   ├── app/
│   │   ├── api/          # Pywebview Bridge API
│   │   ├── core/         # config / database / paths / bootstrap
│   │   ├── models/       # SQLAlchemy 模型 13 张表
│   │   └── services/     # CRUD 业务逻辑
│   ├── alembic/          # 数据库迁移
│   ├── main.py           # 桌面 App 入口
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/          # Bridge API 客户端
│   │   ├── views/        # 6 个核心页面
│   │   ├── router/       # 路由配置
│   │   └── App.vue       # 主布局
│   └── package.json
├── data/                 # SQLite + 附件（开发期）
├── plan/                 # 规划文档
├── QUICKSTART.md         # 本文件
└── README.md
```

## 下一步路线图

- **Phase 2**：合同 + 发票 + 订阅管理（含 AI 订阅追踪）
- **Phase 3**：AI 能力平台（API 集成中心 + 语音识别 + Prompt 库 + Skill 库）⭐
- **Phase 4**：财务扩展（公私分账完善 / 现金流预测 / 税务日历）+ CRM 销售漏斗
- **Phase 5**：个人成长中心（OKR + 复盘 + 决策日志）
- **Phase 6**：知识资产库 + 应急安全
- **Phase 7**：菜单栏 + 全局快捷键 + 通知中心 + .app 打包
