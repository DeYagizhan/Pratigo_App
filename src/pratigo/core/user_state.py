"""Persistence helpers for user-specific state like DB and avatar."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from pratigo.core import paths
from pratigo.core.constants import DEFAULT_AVATAR_FILENAME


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

    packaged_missing = not src.exists()

    if not src.exists():
        try:
            src.parent.mkdir(parents=True, exist_ok=True)
            src.touch(exist_ok=True)
        except Exception:
            pass

    if packaged_missing:
        _reset_avatar_to_default()
        _mark_fresh_install()
        _overwrite_user_db(src=src, dst=dst)
        return dst

    if not dst.exists():
        _overwrite_user_db(src=src, dst=dst)

    return dst


def load_avatar_path() -> Optional[str]:
    """Load the last selected avatar path if it exists on disk."""
    try:
        ensure_user_state_dir()
        path_file = paths.user_avatar_path_file()
        if path_file.exists():
            raw = path_file.read_text(encoding="utf-8").strip()
            if raw:
                resolved = _resolve_avatar_path(raw)
                if resolved:
                    return resolved
    except Exception:
        return None
    return None


def save_avatar_path(path: str) -> None:
    """Persist the selected avatar path to disk."""
    try:
        ensure_user_state_dir()
        raw = _serialize_avatar_path(path)
        paths.user_avatar_path_file().write_text(raw, encoding="utf-8")
    except Exception:
        return None


def consume_fresh_install_flag() -> bool:
    """Return True once if a fresh-install reset was requested."""
    try:
        flag = _fresh_install_flag_path()
        if flag.exists():
            flag.unlink()
            return True
    except Exception:
        return False
    return False


def _fresh_install_flag_path() -> Path:
    return paths.user_state_dir() / "fresh_install.flag"


def _mark_fresh_install() -> None:
    try:
        ensure_user_state_dir()
        _fresh_install_flag_path().write_text("1", encoding="utf-8")
    except Exception:
        pass


def _reset_avatar_to_default() -> None:
    try:
        default_path = paths.assets_dir() / "avatars" / DEFAULT_AVATAR_FILENAME
        if default_path.exists():
            save_avatar_path(str(default_path))
        else:
            try:
                avatar_file = paths.user_avatar_path_file()
                if avatar_file.exists():
                    avatar_file.unlink()
            except Exception:
                pass
    except Exception:
        pass


def _overwrite_user_db(src: Path, dst: Path) -> None:
    try:
        shutil.copy2(src, dst)
        return
    except Exception:
        pass


def _serialize_avatar_path(path: str) -> str:
    try:
        p = Path(path)
    except Exception:
        return str(path)

    try:
        avatars_dir = (paths.assets_dir() / "avatars").resolve()
        p_resolved = p.resolve()
        p_resolved.relative_to(avatars_dir)
        return p_resolved.name
    except Exception:
        return str(p)


def _resolve_avatar_path(raw: str) -> Optional[str]:
    raw = raw.strip()
    if not raw:
        return None

    p = Path(raw)
    if p.exists():
        return str(p)

    candidate = _avatar_path_from_name(raw)
    if candidate:
        return str(candidate)

    if p.name and p.name != raw:
        candidate = _avatar_path_from_name(p.name)
        if candidate:
            return str(candidate)

    return None


def _avatar_path_from_name(name: str) -> Optional[Path]:
    if not name:
        return None

    avatars_dir = paths.assets_dir() / "avatars"

    if "." in name:
        candidate = avatars_dir / name
        return candidate if candidate.exists() else None

    for ext in ("jpeg", "jpg", "png", "webp"):
        candidate = avatars_dir / f"{name}.{ext}"
        if candidate.exists():
            return candidate

    return None

    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("wb"):
            pass
    except Exception:
        pass
