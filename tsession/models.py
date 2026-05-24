from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

__all__ = ['AccountInfo', 'AuthKeyConfig', 'ConversionResult', 'TdataTask']

@dataclass(frozen = True)
class AccountInfo:
    user_id: int
    display_name: str
    username: str | None

@dataclass(frozen = True)
class ConversionResult:
    label: str
    account: AccountInfo | None = None
    string_session: str | None = None
    error: str | None = None

@dataclass(frozen = True)
class AuthKeyConfig:
    auth_key_hex: str
    dc_id: int

@dataclass(frozen = True)
class TdataTask:
    label: str
    tdata_dir: Path
