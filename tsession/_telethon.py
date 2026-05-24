from __future__ import annotations

import asyncio
import logging

from opentele.api import API, APIData
from telethon import TelegramClient
from telethon.sessions import Session, StringSession

from .constants import VERIFY_TIMEOUT_SECONDS
from .models import AccountInfo

__all__ = ['describe_account', 'generate_api', 'to_string_session']

logger = logging.getLogger(__name__)

def generate_api() -> APIData:
    return API.TelegramDesktop.Generate()

def to_string_session(source: Session) -> str:
    string_session = StringSession()
    string_session.set_dc(source.dc_id, source.server_address, source.port)
    string_session.auth_key = source.auth_key
    return string_session.save()

def _format_display_name(first_name: str | None, last_name: str | None) -> str:
    parts = [part for part in (first_name, last_name) if part]
    return ' '.join(parts) if parts else '(no name)'

async def describe_account(client: TelegramClient, label: str) -> AccountInfo:
    me = await asyncio.wait_for(client.get_me(), timeout = VERIFY_TIMEOUT_SECONDS)
    account = AccountInfo(
        user_id = me.id,
        display_name = _format_display_name(me.first_name, me.last_name),
        username = me.username,
    )
    username_label = f'@{account.username}' if account.username else '(none)'
    logger.info('%s connected: id=%s name=%s username=%s', label, account.user_id, account.display_name, username_label)
    return account
