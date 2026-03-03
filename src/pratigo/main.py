"""Entry point and main window wiring for the Pratigo app."""

from __future__ import annotations

import argparse
import os
import secrets
import sys
import traceback
from pathlib import Path
from typing import Optional

# ✅ IMPORTANT: suppress Qt multimedia ffmpeg logs (must be set BEFORE PyQt6 imports)
os.environ.setdefault("QT_LOGGING_RULES", "qt.multimedia.ffmpeg=false")

# ------------------------------------------------------------
# ✅ IMPORTANT: allow running this file directly (script mode)
# If you run: python .../src/pratigo/main.py
# Python must see .../Pratigo_App/src in sys.path so "import pratigo" works.
# ------------------------------------------------------------
_THIS_FILE = Path(__file__).resolve()
_SRC_DIR = _THIS_FILE.parents[1]  # .../Pratigo_App/src
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

if sys.platform.startswith("win"):
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PratigoApp")
    except Exception:
        pass

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QStackedWidget

from pratigo.core import paths, user_state
from pratigo.core.constants import DEFAULT_AVATAR_FILENAME
from pratigo.database.bootstrap import bootstrap_database
from pratigo.ui.audio_manager import AudioManager
from pratigo.ui.theme import get_app_stylesheet

from pratigo.modules.splash_video_page import SplashVideoPage
from pratigo.modules.settings_page import SettingsPage
from pratigo.modules.profile_page import ProfilePage
from pratigo.modules.medical_page import MedicalPage
from pratigo.modules.law_page import LawPage
from pratigo.modules.technical_services_page import TechnicalServicesPage
from pratigo.modules.main_menu_page import MainMenuPage


# ------------------------------------------------------------
# Main Window
# ------------------------------------------------------------
class MainWindow(QMainWindow):
    """Top-level window that owns pages and shared services."""
    def __init__(self, db):
        """Build the main window, stack, and top-level pages."""
        super().__init__()

        self.setWindowTitle("Pratigo – Practical English for Real Situations")
        self.setMinimumSize(1000, 700)

        self.db = db
        self.assets_dir = paths.assets_dir()
        self.audio = AudioManager(assets_dir=self.assets_dir)

        icon_path = self.assets_dir / "app_icon" / "pratigo_mini_logo.ico"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # Return logic (Settings/Profile geri dönüş)
        self._return_widget = None

        # ✅ NEW: in-memory avatar path state (and persisted)
        self._avatar_path: Optional[str] = self._load_saved_avatar_path()

        # Pages
        self.main_menu = MainMenuPage(
            assets_dir=self.assets_dir,
            on_medical=self.show_medical_page,
            on_law=self.show_law_page,
            on_technical_services=self.show_technical_services_page,
            open_profile=self.open_profile,
            open_settings=self.open_settings,
            get_avatar_path=self.get_current_avatar_path,
        )

        self.medical_page = MedicalPage(db=self.db, go_back_callback=self.show_main_menu, audio=self.audio)
        self.law_page = LawPage(db=self.db, go_back_callback=self.show_main_menu, audio=self.audio)
        self.technical_page = TechnicalServicesPage(db=self.db, go_back_callback=self.show_main_menu, audio=self.audio)

        # Profile + Settings (geri dönüş: geldiği sayfaya)
        try:
            self.profile_page = ProfilePage(
                db=self.db,
                on_back=self.close_profile,
                audio=self.audio,
                open_settings_callback=self.open_settings,
                get_avatar_path=self.get_current_avatar_path,
                set_avatar_path=self.set_current_avatar_path,
            )
        except TypeError:
            self.profile_page = ProfilePage(db=self.db, on_back=self.close_profile, audio=self.audio)

        self.settings_page = SettingsPage(
            audio_manager=self.audio,
            on_back=self.close_settings,
            get_avatar_path=self.get_current_avatar_path,
        )

        # Splash video
        self.splash_page = SplashVideoPage(
            assets_dir=self.assets_dir,
            on_finished=self.show_main_menu,
            audio_manager=self.audio,
        )

        # Stack add (sıra önemli)
        self.stack.addWidget(self.splash_page)
        self.stack.addWidget(self.main_menu)
        self.stack.addWidget(self.medical_page)
        self.stack.addWidget(self.law_page)
        self.stack.addWidget(self.technical_page)
        self.stack.addWidget(self.profile_page)
        self.stack.addWidget(self.settings_page)

        # Modüllere global callback enjekte et (TopBar -> Profile/Settings)
        for page in (self.medical_page, self.law_page, self.technical_page):
            if hasattr(page, "open_settings_callback"):
                page.open_settings_callback = self.open_settings
            if hasattr(page, "open_profile_callback"):
                page.open_profile_callback = self.open_profile
            if hasattr(page, "get_avatar_path"):
                page.get_avatar_path = self.get_current_avatar_path
            if hasattr(page, "go_home_callback"):
                page.go_home_callback = self.show_main_menu

        # App açılışında splash
        self.show_splash_page()

    # -------------------------
    # Avatar persistence
    # -------------------------
    def _load_saved_avatar_path(self) -> Optional[str]:
        """Load the persisted avatar path if available."""
        return user_state.load_avatar_path()

    def _save_avatar_path(self, path: str) -> None:
        """Persist the avatar path, swallowing any IO errors."""
        try:
            user_state.save_avatar_path(path)
        except Exception:
            pass

    def _refresh_all_topbars(self) -> None:
        """Refresh avatar icons across any page that has a TopBar."""
        pages = [
            self.main_menu,
            self.medical_page,
            self.law_page,
            self.technical_page,
            self.profile_page,
            self.settings_page,
        ]

        for page in pages:
            if page is None:
                continue

            tb = getattr(page, "topbar", None)
            if tb and hasattr(tb, "refresh_avatar"):
                try:
                    tb.refresh_avatar()
                except Exception:
                    pass

            tb2 = getattr(page, "top_bar", None)
            if tb2 and hasattr(tb2, "refresh_avatar"):
                try:
                    tb2.refresh_avatar()
                except Exception:
                    pass

            if hasattr(page, "refresh_avatar"):
                try:
                    page.refresh_avatar()
                except Exception:
                    pass

    # -------------------------
    # Avatar (TopBar için)
    # -------------------------
    def get_current_avatar_path(self) -> Optional[str]:
        """Return the current avatar path or the default fallback."""
        if self._avatar_path:
            p = Path(self._avatar_path)
            if p.exists():
                return str(p)

        p = self.assets_dir / "avatars" / DEFAULT_AVATAR_FILENAME
        return str(p) if p.exists() else None

    def set_current_avatar_path(self, path: str) -> None:
        """Update the in-memory avatar path and persist it."""
        if not path:
            return

        p = Path(path)
        if not p.exists():
            return

        self._avatar_path = str(p)
        self._save_avatar_path(self._avatar_path)
        self._refresh_all_topbars()

    # -------------------------
    # Click helper
    # -------------------------
    def _play_click(self) -> None:
        """Play the shared click sound if audio is available."""
        if self.audio:
            self.audio.play_click()

    # -------------------------
    # Navigation
    # -------------------------
    def show_splash_page(self):
        """Show the splash screen page."""
        self.stack.setCurrentWidget(self.splash_page)

    def show_main_menu(self):
        """Show the main menu page."""
        self.stack.setCurrentWidget(self.main_menu)

    def show_medical_page(self):
        """Navigate to the Medical module page."""
        self._play_click()
        self.stack.setCurrentWidget(self.medical_page)

    def show_law_page(self):
        """Navigate to the Law module page."""
        self._play_click()
        self.stack.setCurrentWidget(self.law_page)

    def show_technical_services_page(self):
        """Navigate to the Technical Services module page."""
        self._play_click()
        self.stack.setCurrentWidget(self.technical_page)

    # -------------------------
    # Settings (return to last page)
    # -------------------------
    def open_settings(self):
        """Open settings and remember the previous page."""
        self._play_click()
        self._return_widget = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.settings_page)

    def close_settings(self):
        """Close settings and return to the stored page if any."""
        self._play_click()
        if self._return_widget is not None:
            self.stack.setCurrentWidget(self._return_widget)
            self._return_widget = None
        else:
            self.show_main_menu()

    # -------------------------
    # Profile (return to last page)
    # -------------------------
    def open_profile(self):
        """Open profile and remember the previous page."""
        self._play_click()
        self._return_widget = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.profile_page)
        self._refresh_all_topbars()

    def close_profile(self):
        """Close profile and return to the stored page if any."""
        self._play_click()
        if self._return_widget is not None:
            self.stack.setCurrentWidget(self._return_widget)
            self._return_widget = None
        else:
            self.show_main_menu()

    def closeEvent(self, event):
        """Clean up audio and database resources on close."""
        try:
            if hasattr(self, "audio") and self.audio:
                self.audio.stop_music()
            if self.db:
                self.db.close()
        finally:
            super().closeEvent(event)


def run_app():
    """Create the Qt app, load the database, and start the event loop."""
    argv = sys.argv
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument(
        "--unlock-all-levels",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--owner-key",
        default="",
        help=argparse.SUPPRESS,
    )
    cli_args, qt_passthrough = parser.parse_known_args(argv[1:])
    qt_argv = [argv[0], *qt_passthrough]

    try:
        db_path = user_state.ensure_user_db()
        db = bootstrap_database(db_path=db_path)
        if cli_args.unlock_all_levels and _is_owner_unlock_authorized(cli_args.owner_key):
            db.set_force_unlock_all_levels(True)
    except Exception as e:
        detail = traceback.format_exc()
        app = QApplication(qt_argv)
        QMessageBox.critical(
            None,
            "Database Init Failed",
            f"Database could not be initialized.\n\n{e}\n\nDETAILS:\n{detail}",
        )
        sys.exit(1)

    app = QApplication(qt_argv)
    if user_state.consume_fresh_install_flag():
        settings = QSettings("PratigoTeam", "PratigoApp")
        settings.setValue("music_enabled", True)
        settings.setValue("sfx_enabled", True)
        settings.setValue("music_volume", 0.5)
        settings.setValue("sfx_volume", 0.5)
        settings.sync()
    app.setStyleSheet(get_app_stylesheet())
    icon_path = paths.assets_dir() / "app_icon" / "pratigo_mini_logo.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    w = MainWindow(db=db)
    w.show()
    sys.exit(app.exec())


def _is_owner_unlock_authorized(provided_key: str) -> bool:
    """Return True only if the provided key matches the local owner key file."""
    key = (provided_key or "").strip()
    if not key:
        return False

    try:
        key_file = paths.user_state_dir() / "owner_demo.key"
        if not key_file.exists():
            return False
        expected = key_file.read_text(encoding="utf-8").strip()
        if not expected:
            return False
        return secrets.compare_digest(key, expected)
    except Exception:
        return False


if __name__ == "__main__":
    run_app()
