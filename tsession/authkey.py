from __future__ import annotations

import asyncio
import logging

from telethon import TelegramClient
from telethon.crypto import AuthKey
from telethon.sessions import StringSession

from ._telethon import describe_account, generate_api
from .constants import AUTH_KEY_BYTES, DC_ADDRESSES, VERIFY_TIMEOUT_SECONDS
from .errors import ConversionError
from .models import AuthKeyConfig

__all__ = ['convert_auth_key_to_string_session']

logger = logging.getLogger(__name__)

def _parse_auth_key(auth_key_hex: str) -> bytes:
    cleaned = auth_key_hex.strip().lower().removeprefix('0x')
    try:
        raw_auth_key = bytes.fromhex(cleaned)
    except ValueError as E:
        raise ConversionError('auth key is not valid hex') from E

    if len(raw_auth_key) != AUTH_KEY_BYTES:
        raise ConversionError(f'auth key must be {AUTH_KEY_BYTES} bytes ({AUTH_KEY_BYTES * 2} hex chars), got {len(raw_auth_key)}')

    return raw_auth_key

def _build_string_session(raw_auth_key: bytes, dc_id: int) -> StringSession:
    if dc_id not in DC_ADDRESSES:
        raise ConversionError(f'unknown dc id {dc_id}, expected one of {sorted(DC_ADDRESSES)}')

    server_address, port = DC_ADDRESSES[dc_id]
    string_session = StringSession()
    string_session.set_dc(dc_id, server_address, port)
    string_session.auth_key = AuthKey(raw_auth_key)
    return string_session

async def _verify_string_session(string_session: StringSession, label: str) -> None:
    api = generate_api()
    client = TelegramClient(
        string_session,
        api.api_id,
        api.api_hash,
        timeout = VERIFY_TIMEOUT_SECONDS,
        connection_retries = 1,
        request_retries = 1,
        retry_delay = 0,
    )
    try:
        await asyncio.wait_for(client.connect(), timeout = VERIFY_TIMEOUT_SECONDS)
        authorized = await asyncio.wait_for(client.is_user_authorized(), timeout = VERIFY_TIMEOUT_SECONDS)
        if not authorized:
            raise ConversionError('auth key did not authorize, check the key and dc id')

        await describe_account(client, label)
    except asyncio.TimeoutError as E:
        raise ConversionError('verification timed out, the auth key likely does not match the given dc id') from E
    finally:
        await client.disconnect()

async def convert_auth_key_to_string_session(config: AuthKeyConfig) -> str:
    raw_auth_key = _parse_auth_key(config.auth_key_hex)
    string_session = _build_string_session(raw_auth_key, config.dc_id)
    await _verify_string_session(string_session, 'authkey')
    return string_session.save()
