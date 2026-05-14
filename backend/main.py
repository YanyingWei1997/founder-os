"""桌面 App 主入口 — Pywebview 启动器。

用法:
    uv run python main.py            # 加载前端编译产物（frontend/dist）
    uv run python main.py --dev      # 开发模式，加载 Vite 开发服务器
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import webview


BACKEND_DIR = Path(__file__).parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist" / "index.html"
DEV_SERVER_URL = "http://localhost:5173"


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def ensure_database() -> None:
    """启动时确保数据库 schema 是最新的，并写入预置数据。"""
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")

    from app.core.bootstrap import bootstrap_initial_data
    bootstrap_initial_data()


def get_initial_url() -> str:
    """开发模式优先用 Vite 开发服务器，否则用编译产物。"""
    if "--dev" in sys.argv:
        return DEV_SERVER_URL
    if FRONTEND_DIST.exists():
        return str(FRONTEND_DIST)
    raise RuntimeError(
        f"前端编译产物不存在：{FRONTEND_DIST}\n"
        f"请先运行：cd ../frontend && npm run build"
    )


def main() -> None:
    setup_logging()
    log = logging.getLogger(__name__)

    log.info("初始化数据库...")
    ensure_database()
    log.info("数据库就绪")

    # 延迟导入：确保 DB 就绪后再加载 API 层
    from app.api import BridgeApi

    api = BridgeApi()
    log.info("启动 Pywebview 窗口 → %s", get_initial_url())

    webview.create_window(
        title="公司管理系统",
        url=get_initial_url(),
        js_api=api,
        width=1280,
        height=800,
        min_size=(960, 600),
        text_select=True,
    )
    webview.start(debug="--dev" in sys.argv)


if __name__ == "__main__":
    main()
