from __future__ import annotations

import logging
import sys

__all__ = ['configure_logging']

_GREEN = '\033[92m'
_RESET = '\033[0m'
_NOISY_LOGGERS = ('telethon', 'opentele')

class _TimeFormatter(logging.Formatter):
    def __init__(self, use_color: bool) -> None:
        super().__init__(datefmt = '%H:%M:%S')
        self._use_color = use_color

    def format(self, record: logging.LogRecord) -> str:
        timestamp = self.formatTime(record, self.datefmt)
        prefix = f'{_GREEN}[{timestamp}]{_RESET}' if self._use_color else f'[{timestamp}]'
        return f'{prefix} {record.getMessage()}'

def configure_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(_TimeFormatter(use_color = sys.stderr.isatty()))
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(level)
    root_logger.addHandler(handler)
    for noisy_logger in _NOISY_LOGGERS:
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)
