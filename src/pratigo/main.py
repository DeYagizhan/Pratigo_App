# C:\Users\yigit\OneDrive\Desktop\proje\Pratigo_App\src\pratigo\main.py

from __future__ import annotations

import inspect
import os
import shutil
import sys
import traceback
from pathlib import Path
from typing import Optional

# ------------------------------------------------------------
# ✅ IMPORTANT: allow running this file directly (script mode)
# If you run: python .../src/pratigo/main.py
# Python must see .../Pratigo_App/src in sys.path so "import pratigo" works.
# ------------------------------------------------------------
_THIS_FILE = Path(__file__).resolve()
_SRC_DIR = _THIS_FILE.parents[1]  # .../Pratigo_App/src
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QStackedWidget

from pratigo.database.bootstrap import bootstrap_database
from pratigo.ui.audio_manager import AudioManager
from pratigo.ui.theme import get_app_stylesheet

from pratigo.modules.splash_video_page import SplashVideoPage
from pratigo.modules.settings_page import SettingsPage
from pratigo.modules.profile_page import ProfilePage
from pratigo.modules.medical_page import MedicalPage
from pratigo.modules.law_page import LawPage
from pratigo.modules.technical_services_page import TechnicalServicesPage

# Main menu page (senin gerçek main menü sayfan)
from pratigo.modules.main_menu_page import MainMenuPage


# ------------------------------------------------------------
# Paths
# ------------------------------------------------------------
def pkg_dir() -> Path:
    return Path(__file__).resolve().parent


def assets_dir() -> Path:
    return pkg_dir() / "assets"


def packaged_db_path() -> Path:
    return pkg_dir() / "database" / "pratigo.db"


def user_state_dir() -> Path:
    # C:\Users\<you>\.pratigo
    return Path.home() / ".pratigo"


def user_db_path() -> Path:
    return user_state_dir() / "pratigo.db"


# ✅ NEW: persist avatar selection
def user_avatar_path_file() -> Path:
    return user_state_dir() / "selected_avatar_path.txt"


def ensure_user_db() -> Path:
    """
    OneDrive içindeki db bazen kilit/izin çıkarabiliyor.
    Bu yüzden packaged db'yi user klasörüne kopyalayıp oradan çalıştırıyoruz.
    """
    user_state_dir().mkdir(parents=True, exist_ok=True)

    src = packaged_db_path()
    dst = user_db_path()

    if not src.exists():
        raise FileNotFoundError(f"Packaged database not found: {src}")

    # İlk kez ya da bozuksa kopyala
    if not dst.exists():
        shutil.copy2(src, dst)

    return dst


def bootstrap_database_safe():
    """
    bootstrap_database() imzası farklı olabilir.
    - bootstrap_database()
    - bootstrap_database(db_path=...)
    - bootstrap_database(path=...)
    - bootstrap_database(database_path=...)
    gibi ihtimallere karşı güvenli çağrı.
    """
    db_file = ensure_user_db()

    try:
        sig = inspect.signature(bootstrap_database)
        params = sig.parameters

        # En yaygın isimler
        if "db_path" in params:
            return bootstrap_database(db_path=db_file)
        if "database_path" in params:
            return bootstrap_database(database_path=db_file)
        if "path" in params:
            return bootstrap_database(path=db_file)

        # Hiç arg almıyorsa: geç, ama önce CWD'yi ayarlayalım
        os.chdir(str(pkg_dir()))
        return bootstrap_database()

    except Exception:
        # Son çare: yine de arg'sız dene
        os.chdir(str(pkg_dir()))
        return bootstrap_database()


# ------------------------------------------------------------
# Main Window
# ------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()

        self.setWindowTitle("Pratigo – Practical English for Real Situations")
        self.setMinimumSize(1000, 700)

        self.db = db
        self.assets_dir = assets_dir()
        self.audio = AudioManager(assets_dir=self.assets_dir)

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

        self.medical_page = MedicalPage(
            db=self.db,
            go_back_callback=self.show_main_menu,
            audio=self.audio,
        )
        self.law_page = LawPage(
            db=self.db,
            go_back_callback=self.show_main_menu,
            audio=self.audio,
        )
        self.technical_page = TechnicalServicesPage(
            db=self.db,
            go_back_callback=self.show_main_menu,
            audio=self.audio,
        )

        # Profile + Settings (geri dönüş: geldiği sayfaya)
        # ProfilePage imzası farklı olabilir diye güvenli kuruyoruz.
        try:
            self.profile_page = ProfilePage(
                db=self.db,
                on_back=self.close_profile,
                audio=self.audio,
                open_settings_callback=self.open_settings,
                get_avatar_path=self.get_current_avatar_path,
                set_avatar_path=self.set_current_avatar_path,  # ✅ avatar change comes here
            )
        except TypeError:
            self.profile_page = ProfilePage(db=self.db, on_back=self.close_profile, audio=self.audio)

        self.settings_page = SettingsPage(audio_manager=self.audio, on_back=self.close_settings)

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
    # ✅ NEW: Avatar persistence
    # -------------------------
    def _load_saved_avatar_path(self) -> Optional[str]:
        r"""
        If user selected an avatar before, load it from:
        ~\.pratigo\selected_avatar_path.txt
        """
        try:
            user_state_dir().mkdir(parents=True, exist_ok=True)
            f = user_avatar_path_file()
            if f.exists():
                p = f.read_text(encoding="utf-8").strip()
                if p:
                    pp = Path(p)
                    if pp.exists():
                        return str(pp)
        except Exception:
            pass
        return None

    def _save_avatar_path(self, path: str) -> None:
        try:
            user_state_dir().mkdir(parents=True, exist_ok=True)
            user_avatar_path_file().write_text(str(path), encoding="utf-8")
        except Exception:
            pass

    def _refresh_all_topbars(self) -> None:
        """
        Tries to refresh avatar on any page that contains a TopBar instance.
        We keep it defensive to not break existing logic.
        """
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

            # Most of your pages store it as `self.topbar`
            tb = getattr(page, "topbar", None)
            if tb and hasattr(tb, "refresh_avatar"):
                try:
                    tb.refresh_avatar()
                except Exception:
                    pass

            # Some pages might use `top_bar`
            tb2 = getattr(page, "top_bar", None)
            if tb2 and hasattr(tb2, "refresh_avatar"):
                try:
                    tb2.refresh_avatar()
                except Exception:
                    pass

            # Some might expose a method
            if hasattr(page, "refresh_avatar"):
                try:
                    page.refresh_avatar()
                except Exception:
                    pass

    # -------------------------
    # Avatar (TopBar için)
    # -------------------------
    def get_current_avatar_path(self) -> Optional[str]:
        # 1) If selected/persisted, use it
        if self._avatar_path:
            p = Path(self._avatar_path)
            if p.exists():
                return str(p)

        # 2) fallback default: avatar_1.jpeg
        p = assets_dir() / "avatars" / "avatar_1.jpeg"
        return str(p) if p.exists() else None

    def set_current_avatar_path(self, path: str) -> None:
        """
        Called by ProfilePage when user selects a new avatar.
        This updates TopBar avatar everywhere.
        """
        if not path:
            return

        p = Path(path)
        if not p.exists():
            return

        self._avatar_path = str(p)
        self._save_avatar_path(self._avatar_path)
        self._refresh_all_topbars()

    # -------------------------
    # Navigation
    # -------------------------
    def show_splash_page(self):
        self.stack.setCurrentWidget(self.splash_page)

    def show_main_menu(self):
        self.stack.setCurrentWidget(self.main_menu)

    def show_medical_page(self):
        if self.audio:
            self.audio.play_click()
        self.stack.setCurrentWidget(self.medical_page)

    def show_law_page(self):
        if self.audio:
            self.audio.play_click()
        self.stack.setCurrentWidget(self.law_page)

    def show_technical_services_page(self):
        if self.audio:
            self.audio.play_click()
        self.stack.setCurrentWidget(self.technical_page)

    # -------------------------
    # Settings (return to last page)
    # -------------------------
    def open_settings(self):
        if self.audio:
            self.audio.play_click()
        self._return_widget = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.settings_page)

    def close_settings(self):
        if self.audio:
            self.audio.play_click()
        if self._return_widget is not None:
            self.stack.setCurrentWidget(self._return_widget)
            self._return_widget = None
        else:
            self.show_main_menu()

    # -------------------------
    # Profile (return to last page)
    # -------------------------
    def open_profile(self):
        if self.audio:
            self.audio.play_click()
        self._return_widget = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.profile_page)

        # ensure topbar shows latest avatar when opened
        self._refresh_all_topbars()

    def close_profile(self):
        if self.audio:
            self.audio.play_click()
        if self._return_widget is not None:
            self.stack.setCurrentWidget(self._return_widget)
            self._return_widget = None
        else:
            self.show_main_menu()

    def closeEvent(self, event):
        try:
            if hasattr(self, "audio") and self.audio:
                self.audio.stop_music()
            if self.db:
                self.db.close()
        finally:
            super().closeEvent(event)


def run_app():
    try:
        db = bootstrap_database_safe()
    except Exception as e:
        # Gerçek hatayı gösterelim (DB neden açılmadı?)
        detail = traceback.format_exc()
        app = QApplication(sys.argv)
        QMessageBox.critical(
            None,
            "Database Init Failed",
            f"Database could not be initialized.\n\n{e}\n\nDETAILS:\n{detail}",
        )
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setStyleSheet(get_app_stylesheet())

    w = MainWindow(db=db)
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
