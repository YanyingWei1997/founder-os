"""API Key 加密金库 — 使用本地主密钥（Fernet AES）。

设计：
- 首次启动生成 32 字节随机主密钥，写入 ~/.../master.key（权限 0600）
- 所有 API Key 用 Fernet 加密后存数据库
- 后续可升级到 macOS Keychain（通过 keyring 库或 pyobjc）
"""

from __future__ import annotations

import os
from pathlib import Path

from cryptography.fernet import Fernet

from app.core.paths import get_data_dir


def _master_key_path() -> Path:
    return get_data_dir() / "master.key"


def _ensure_master_key() -> bytes:
    path = _master_key_path()
    if path.exists():
        return path.read_bytes().strip()
    key = Fernet.generate_key()
    path.write_bytes(key)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return key


_fernet: Fernet | None = None


def _cipher() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(_ensure_master_key())
    return _fernet


def encrypt(plaintext: str) -> str:
    if not plaintext:
        return ""
    return _cipher().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    return _cipher().decrypt(ciphertext.encode("utf-8")).decode("utf-8")


def mask(plaintext: str, visible: int = 4) -> str:
    """脱敏显示：sk-xxxx...abcd"""
    if not plaintext:
        return ""
    if len(plaintext) <= visible * 2:
        return "*" * len(plaintext)
    return plaintext[:visible] + "*" * (len(plaintext) - visible * 2) + plaintext[-visible:]
