"""SQLAlchemy engine 与 Session 管理。"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import CONFIG, get_database_url


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def _create_engine() -> Engine:
    engine = create_engine(
        get_database_url(),
        echo=CONFIG.sqlalchemy_echo,
        future=True,
        connect_args={"check_same_thread": False},  # pywebview 可能跨线程调用
    )

    # SQLite 启用外键 + WAL 模式（写并发 + 崩溃安全）
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, _):  # noqa: ANN001
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
        cur.close()

    return engine


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = _create_engine()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )
    return _SessionLocal


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """事务上下文 — 自动 commit / rollback。"""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
