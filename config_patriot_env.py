"""Small, deterministic helpers for writing JSON configuration safely."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def atomic_write_json(filepath: str | os.PathLike[str], data: Any, logger: Any = None) -> None:
    """Write *data* as UTF-8 JSON, atomically replacing ``filepath``.

    The temporary file is created in the target directory so ``os.replace``
    remains an atomic same-filesystem operation.  If serialization or writing
    fails, the existing target is left untouched and the temporary file is
    removed.
    """
    target = Path(filepath)
    serialized = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent)
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as temporary:
            temporary.write(serialized)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_name, target)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise

    if logger is not None:
        logger.debug("JSON configuration written atomically")
