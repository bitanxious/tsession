from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from opentele.api import UseCurrentSession
from opentele.td import TDesktop
from telethon import TelegramClient

from ._telethon import describe_account, generate_api, to_string_session
from .constants import DEFAULT_WORKERS, MAX_ATTEMPTS, TDATA_MARKER
from .errors import ConversionError
from .models import AccountInfo, ConversionResult, TdataTask

__all__ = ['convert_tdata_batch', 'convert_tdata_dir']

logger = logging.getLogger(__name__)

def _find_tdata_dirs(root: Path) -> list[Path]:
    tdata_dirs: list[Path] = []
    for marker in sorted(root.rglob(TDATA_MARKER)):
        if marker.is_file() and marker.parent not in tdata_dirs:
            tdata_dirs.append(marker.parent)

    if not tdata_dirs:
        raise ConversionError(f'no tdata folder (missing {TDATA_MARKER}) found in: {root}')

    return tdata_dirs

@contextmanager
def _resolve_tdata_dirs(input_path: Path) -> Iterator[list[Path]]:
    if not input_path.exists():
        raise ConversionError(f'input path not found: {input_path}')

    if input_path.is_dir():
        yield _find_tdata_dirs(input_path)
        return

    if input_path.suffix.lower() != '.zip':
        raise ConversionError(f'unsupported input, expected a folder or .zip: {input_path}')

    with TemporaryDirectory(prefix = 'tdata_') as temp_dir:
        try:
            with ZipFile(input_path) as archive:
                archive.extractall(temp_dir)
        except BadZipFile as E:
            raise ConversionError(f'invalid zip archive: {input_path}') from E

        yield _find_tdata_dirs(Path(temp_dir))

def _load_tdesktop(tdata_dir: Path) -> TDesktop:
    tdesk = TDesktop(str(tdata_dir))
    if not tdesk.isLoaded():
        raise ConversionError(f'no valid account found in tdata folder: {tdata_dir}')

    return tdesk

async def _export_string_session(tdesk: TDesktop, label: str) -> tuple[str, AccountInfo]:
    client: TelegramClient = await tdesk.ToTelethon(flag = UseCurrentSession, api = generate_api())
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise ConversionError('converted session is not authorized')

        account = await describe_account(client, label)
        return to_string_session(client.session), account
    finally:
        await client.disconnect()

async def convert_tdata_dir(tdata_dir: Path, label: str) -> tuple[str, AccountInfo]:
    tdesk = _load_tdesktop(tdata_dir)
    return await _export_string_session(tdesk, label)

def _convert_task(task: TdataTask) -> ConversionResult:
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            string_session, account = asyncio.run(convert_tdata_dir(task.tdata_dir, task.label))
            return ConversionResult(label = task.label, account = account, string_session = string_session)
        except ConversionError as E:
            logger.error('%s: %s', task.label, E)
            return ConversionResult(label = task.label, error = str(E))
        except Exception as E:
            logger.warning('%s: attempt %d/%d failed: %s', task.label, attempt, MAX_ATTEMPTS, E)
            last_error = E

    logger.error('%s: giving up after %d attempts: %s', task.label, MAX_ATTEMPTS, last_error)
    return ConversionResult(label = task.label, error = f'unexpected error: {last_error}')

def _collect_tasks(input_paths: Sequence[Path], stack: ExitStack) -> tuple[list[TdataTask], list[ConversionResult]]:
    tasks: list[TdataTask] = []
    errors: list[ConversionResult] = []
    for input_path in input_paths:
        try:
            tdata_dirs = stack.enter_context(_resolve_tdata_dirs(input_path))
        except ConversionError as E:
            logger.error('%s: %s', input_path.name, E)
            errors.append(ConversionResult(label = input_path.name, error = str(E)))
            continue

        for index, tdata_dir in enumerate(tdata_dirs, start = 1):
            label = input_path.name if len(tdata_dirs) == 1 else f'{input_path.name}#{index}'
            tasks.append(TdataTask(label = label, tdata_dir = tdata_dir))

    return tasks, errors

def convert_tdata_batch(input_paths: Sequence[Path], max_workers: int = DEFAULT_WORKERS) -> list[ConversionResult]:
    with ExitStack() as stack:
        tasks, results = _collect_tasks(input_paths, stack)
        if not tasks:
            return results

        with ThreadPoolExecutor(max_workers = max(1, min(max_workers, len(tasks)))) as executor:
            futures = {executor.submit(_convert_task, task): task for task in tasks}
            for future in as_completed(futures):
                results.append(future.result())

    return results
