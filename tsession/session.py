from __future__ import annotations

import logging
from pathlib import Path

from telethon.sessions.sqlite import SQLiteSession

from ._telethon import to_string_session
from .errors import ConversionError

__all__ = ['convert_session_file']

logger = logging.getLogger(__name__)

def convert_session_file(session_path: str | Path) -> str:
    path = Path(session_path)
    if not path.is_file():
        raise ConversionError(f'session file not found: {path}')

    try:
        session = SQLiteSession(str(path))
    except Exception as E:
        raise ConversionError(f'could not read session file: {path}') from E

    if session.auth_key is None:
        raise ConversionError(f'no auth key in session file: {path}')

    string_session = to_string_session(session)
    logger.info('read session file %s', path)
    return string_session
