from __future__ import annotations

__all__ = [
    'AUTH_KEY_BYTES',
    'DC_ADDRESSES',
    'DEFAULT_WORKERS',
    'MAX_ATTEMPTS',
    'TDATA_MARKER',
    'VERIFY_TIMEOUT_SECONDS',
]

TDATA_MARKER = 'key_datas'
AUTH_KEY_BYTES = 256
VERIFY_TIMEOUT_SECONDS = 15
DEFAULT_WORKERS = 4
MAX_ATTEMPTS = 3
DC_ADDRESSES: dict[int, tuple[str, int]] = {
    1: ('149.154.175.53', 443),
    2: ('149.154.167.51', 443),
    3: ('149.154.175.100', 443),
    4: ('149.154.167.91', 443),
    5: ('91.108.56.130', 443),
}
