from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence
from pathlib import Path

from .authkey import convert_auth_key_to_string_session
from .constants import DEFAULT_WORKERS
from .models import AuthKeyConfig, ConversionResult
from .session import convert_session_file
from .tdata import convert_tdata_batch

__all__ = ['TelethonSessionConverter']

logger = logging.getLogger(__name__)

def _write_output(string_session: str, output_path: Path | None) -> None:
    if output_path is not None:
        output_path.write_text(string_session, encoding = 'utf-8')
        logger.info('wrote string session to %s', output_path)

def _write_results(results: Sequence[ConversionResult], output_dir: Path | None) -> None:
    if output_dir is not None:
        output_dir.mkdir(parents = True, exist_ok = True)

    for result in results:
        if result.account is None or result.string_session is None:
            continue

        if output_dir is not None:
            target = output_dir / f'{result.account.user_id}.txt'
            target.write_text(result.string_session, encoding = 'utf-8')
            logger.info('%s -> %s', result.label, target)
        else:
            logger.info('%s (%s):\n%s', result.label, result.account.display_name, result.string_session)

class TelethonSessionConverter:
    def __init__(self, max_workers: int = DEFAULT_WORKERS) -> None:
        self._max_workers = max_workers

    def from_tdata(self, input_paths: Sequence[str | Path], output_dir: str | Path | None = None) -> list[ConversionResult]:
        paths = [Path(input_path) for input_path in input_paths]
        results = convert_tdata_batch(paths, self._max_workers)
        _write_results(results, Path(output_dir) if output_dir is not None else None)
        succeeded = sum(1 for result in results if result.error is None)
        logger.info('converted %d/%d tdata inputs', succeeded, len(results))
        return results

    def from_auth_key(self, auth_key_hex: str, dc_id: int, output_path: str | Path | None = None) -> str:
        config = AuthKeyConfig(auth_key_hex = auth_key_hex, dc_id = dc_id)
        string_session = asyncio.run(convert_auth_key_to_string_session(config))
        _write_output(string_session, Path(output_path) if output_path is not None else None)
        return string_session

    def from_session_file(self, session_path: str | Path, output_path: str | Path | None = None) -> str:
        string_session = convert_session_file(session_path)
        _write_output(string_session, Path(output_path) if output_path is not None else None)
        return string_session
