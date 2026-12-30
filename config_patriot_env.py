"""Atomic JSON config writes and manifest verification for patriot_palm_tree.

Fail-closed: invalid payloads raise before any write, writes go to a
temporary file in the target directory and are moved into place with
os.replace, and concurrent writers to the same path are serialized.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Mapping, Union

PathLike = Union[str, os.PathLike]

_locks_guard = threading.Lock()
_path_locks: dict[str, threading.Lock] = {}


def _lock_for(path: Path) -> threading.Lock:
    key = str(path.resolve())
    with _locks_guard:
        lock = _path_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _path_locks[key] = lock
        return lock


def atomic_write_json(
    filepath: PathLike,
    data: Mapping[str, Any],
    logger: logging.Logger | None = None,
) -> Path:
    """Serialize ``data`` as JSON and atomically replace ``filepath``.

    Raises TypeError/ValueError for a non-mapping or non-serializable
    payload without touching the existing file.
    """
    if not isinstance(data, Mapping):
        raise TypeError("data must be a mapping")
    # Serialize first so a bad payload never truncates the target.
    text = json.dumps(dict(data), indent=2, sort_keys=True) + "\n"

    target = Path(filepath)
    target.parent.mkdir(parents=True, exist_ok=True)

    with _lock_for(target):
        fd, tmp_name = tempfile.mkstemp(
            dir=str(target.parent), prefix=target.name + ".", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, target)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
    if logger is not None:
        logger.debug("atomic_write_json wrote %s", target)
    return target


def verify_config_manifest(
    filepath: PathLike,
    logger: logging.Logger | None = None,
) -> bool:
    """Verify a config manifest file is a well-formed JSON object.

    Returns True only when the file exists, parses as a non-empty JSON
    object, and any known string fields actually hold strings. Raises
    FileNotFoundError for a missing file and ValueError for malformed
    content; never returns True for a manifest it could not read.
    """
    target = Path(filepath)
    raw = target.read_text(encoding="utf-8")  # FileNotFoundError propagates
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"config manifest is not valid JSON: {target}") from exc
    if not isinstance(parsed, dict) or not parsed:
        raise ValueError(f"config manifest must be a non-empty JSON object: {target}")
    for field in ("framework_standard", "encoding", "protocol", "authority"):
        if field in parsed and not isinstance(parsed[field], str):
            raise ValueError(f"config manifest field {field!r} must be a string")
    if logger is not None:
        logger.debug("verify_config_manifest ok: %s", target)
    return True
