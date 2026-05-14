"""路径管理 — 区分开发模式和打包后的数据位置。"""

from __future__ import annotations

import os
import sys
from pathlib import Path


APP_NAME = "公司管理系统"


def is_frozen() -> bool:
    """是否运行在 py2app 打包后的 .app 中。"""
    return getattr(sys, "frozen", False) or hasattr(sys, "_MEIPASS")


def get_data_dir() -> Path:
    """运行时数据目录。开发期用 ./data，打包后用 ~/Library/Application Support/。"""
    if is_frozen():
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        env_override = os.environ.get("COMPANY_MGMT_DATA_DIR")
        if env_override:
            base = Path(env_override)
        else:
            base = Path(__file__).resolve().parents[3] / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base


def get_db_path() -> Path:
    return get_data_dir() / "company_mgmt.db"


def get_attachments_dir() -> Path:
    d = get_data_dir() / "attachments"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_recordings_dir() -> Path:
    d = get_data_dir() / "recordings"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_backups_dir() -> Path:
    d = get_data_dir() / "backups"
    d.mkdir(parents=True, exist_ok=True)
    return d
