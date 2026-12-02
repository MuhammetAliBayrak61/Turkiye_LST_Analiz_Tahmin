"""Atomic provenance records. No connection strings or signed URLs."""
from datetime import datetime, timezone
from pathlib import Path
import json
import os
from uuid import uuid4
from contextlib import contextmanager
import shutil
import tempfile
from registry import sha256

def now():
    return datetime.now(timezone.utc).isoformat()

def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    try:
        temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf8')
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def inputs(paths):
    return {str(p): sha256(p) for p in map(Path, paths) if p.is_file()}


@contextmanager
def new_directory(path):
    """Commit a complete new output directory, removing only our failed scratch work."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f'Existing output is preserved: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=path.name + '.partial-', dir=path.parent))
    try:
        yield temporary
        if path.exists():
            raise FileExistsError(f'Output was created by another process: {path}')
        temporary.rename(path)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
