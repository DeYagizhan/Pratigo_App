"""Filesystem path helpers for packaged assets and user state."""

from __future__ import annotations

from pathlib import Path


def pkg_dir() -> Path:
    """Return the root directory of the pratigo package."""
    return Path(__file__).resolve().parents[1]


def assets_dir() -> Path:
    """Return the assets directory under the package."""
    return pkg_dir() / "assets"


def data_dir() -> Path:
    """Return the data directory under the package."""
    return pkg_dir() / "data"


def packaged_db_path() -> Path:
    """Return the shipped database file inside the package."""
    return pkg_dir() / "database" / "pratigo.db"


def user_state_dir() -> Path:
    """Return the user state folder (e.g. ~/.pratigo)."""
    return Path.home() / ".pratigo"


def user_db_path() -> Path:
    """Return the path of the user database copy."""
    return user_state_dir() / "pratigo.db"


def user_avatar_path_file() -> Path:
    """Return the file that stores the selected avatar path."""
    return user_state_dir() / "selected_avatar_path.txt"
