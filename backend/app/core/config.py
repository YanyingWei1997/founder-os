"""应用配置 — 不可变全局设置。"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.paths import get_db_path


@dataclass(frozen=True)
class AppConfig:
    """启动时确定的应用级配置。运行时可变配置存数据库 settings 表。"""

    app_name: str = "公司管理系统"
    schema_version: str = "1.1"
    default_currency: str = "CNY"
    sqlalchemy_echo: bool = False  # SQL 日志开关，调试时打开


CONFIG = AppConfig()


def get_database_url() -> str:
    return f"sqlite:///{get_db_path()}"
