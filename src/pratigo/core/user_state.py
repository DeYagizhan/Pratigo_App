"""Persistence helpers for user-specific state like DB and avatar."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from pratigo.core import paths


def ensure_user_state_dir() -> Path:
    """Create the user state directory if needed and return it."""
    state_dir = paths.user_state_dir()
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir


def ensure_user_db() -> Path:
    """
    Ensure a writable user database copy exists and return its path.

    OneDrive may lock packaged files, so the app runs from a user copy.
    """
    ensure_user_state_dir()

    src = paths.packaged_db_path()
    dst = paths.user_db_path()

    if not src.exists():
        raise FileNotFoundError(f"Packaged database not found: {src}")

    if not dst.exists():
        shutil.copy2(src, dst)

    return dst


def load_avatar_path() -> Optional[str]:
    """Load the last selected avatar path if it exists on disk."""
    try:
        ensure_user_state_dir()
        path_file = paths.user_avatar_path_file()
        if path_file.exists():
            raw = path_file.read_text(encoding="utf-8").strip()
            if raw:
                p = Path(raw)
                if p.exists():
                    return str(p)
    except Exception:
        return None
    return None


def save_avatar_path(path: str) -> None:
    """Persist the selected avatar path to disk."""
    try:
        ensure_user_state_dir()
        paths.user_avatar_path_file().write_text(str(path), encoding="utf-8")
    except Exception:
        return None
