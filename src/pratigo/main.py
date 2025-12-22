import sys
import os
from pathlib import Path

# --- PYTHON PATH DÜZENLEME (src klasörünü arama yoluna ekle) ---
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))   # .../src/pratigo
SRC_DIR = os.path.dirname(CURRENT_DIR)                     # .../src

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
# ---------------------------------------------------------------

from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
)
from PyQt6.QtCore import Qt

from pratigo.modules.medical_page import MedicalPage
from pratigo.modules.law_page import LawPage
from pratigo.modules.technical_services_page import TechnicalServicesPage

# ✅ NEW PAGES
from pratigo.modules.start_page import StartPage
from pratigo.modules.profile_page import ProfilePage
from pratigo.modules.settings_page import SettingsPage

# ✅ Audio manager (background + sfx)
from pratigo.ui.audio_manager import AudioManager

from pratigo.database.bootstrap import bootstrap_database


class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()

        self.setWindowTitle("Pratigo – Practical English for Real Situations")
        self.setGeometry(200, 200, 900, 600)

        # ✅ Shared DB (bootstrap'tan gelen)
        self.db = db

        # ✅ Assets + Audio
        assets_dir = Path(__file__).resolve().parent / "assets"
        self.audio = AudioManager(assets_dir=assets_dir)
        self.audio.start_music()

        # ✅ Stack navigation
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # ✅ Settings dönüş noktası (hangi sayfadan geldik)
        self._return_widget = None

        # -------------------------
        # Pages
        # -------------------------
        # Start page
        self.start_page = StartPage(on_start=self.show_main_menu, audio=self.audio)

        # Main menu + modules
        self.main_menu = self._build_main_menu()

        self.medical_page = MedicalPage(db=self.db, go_back_callback=self.show_main_menu, audio=self.audio)
        self.law_page = LawPage(db=self.db, go_back_callback=self.show_main_menu, audio=self.audio)
        self.technical_page = TechnicalServicesPage(db=self.db, go_back_callback=self.show_main_menu, audio=self.audio)

        # Profile + Settings
        # ✅ Profile'a settings callback ver (ProfilePage bunu destekliyorsa çalışır, desteklemiyorsa sorun çıkarmaz)
        try:
            self.profile_page = ProfilePage(
                db=self.db,
                on_back=self.show_main_menu,
                audio=self.audio,
                open_settings_callback=self.open_settings
            )
        except TypeError:
            # Eski ProfilePage signature'ı için fallback
            self.profile_page = ProfilePage(db=self.db, on_back=self.show_main_menu, audio=self.audio)

        # ✅ Settings artık "geri" yapınca geldiği sayfaya dönecek
        self.settings_page = SettingsPage(audio_manager=self.audio, on_back=self.close_settings)

        # ✅ Modüllere settings callback enjekte et (BaseModulePage bunu runtime okur)
        for page in (self.medical_page, self.law_page, self.technical_page):
            if hasattr(page, "open_settings_callback"):
                page.open_settings_callback = self.open_settings

            # ✅ Eğer modül içinde questions_page instance varsa, ona da inject et
            # (BaseModulePage QuestionsPage'i init ederken callback None kalmış olabilir)
            if hasattr(page, "questions_page"):
                qp = getattr(page, "questions_page")
                if hasattr(qp, "open_settings_callback"):
                    qp.open_settings_callback = self.open_settings

        # Stack add
        self.stack.addWidget(self.start_page)
        self.stack.addWidget(self.main_menu)
        self.stack.addWidget(self.medical_page)
        self.stack.addWidget(self.law_page)
        self.stack.addWidget(self.technical_page)
        self.stack.addWidget(self.profile_page)
        self.stack.addWidget(self.settings_page)

        # ✅ App açılışında Start ekranı
        self.show_start_page()

    # =========================
    # ANA MENÜ SAYFASI
    # =========================
    def _build_main_menu(self):
        central_widget = QWidget()
        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        title_label = QLabel("Pratigo – Practical English for Real Situations")
        title_font = title_label.font()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title_label)
        layout.addStretch()

        btn_medical = QPushButton("Medical")
        btn_law = QPushButton("Law")
        btn_technical = QPushButton("Technical Services")

        # ✅ Profile + Settings (app-like)
        btn_profile = QPushButton("Profile")
        btn_settings = QPushButton("Settings")

        for btn in (btn_medical, btn_law, btn_technical, btn_profile, btn_settings):
            btn.setMinimumHeight(40)
            layout.addWidget(btn)

        layout.addStretch()

        # Click sound + navigation
        btn_medical.clicked.connect(self.show_medical_page)
        btn_law.clicked.connect(self.show_law_page)
        btn_technical.clicked.connect(self.show_technical_services_page)
        btn_profile.clicked.connect(self.show_profile_page)

        # ✅ Settings artık global open_settings
        btn_settings.clicked.connect(self.open_settings)

        return central_widget

    # =========================
    # SAYFA GEÇİŞLERİ
    # =========================
    def show_start_page(self):
        self.stack.setCurrentWidget(self.start_page)

    def show_main_menu(self):
        self.stack.setCurrentWidget(self.main_menu)

    def show_medical_page(self):
        self.audio.play_click()
        self.stack.setCurrentWidget(self.medical_page)

    def show_law_page(self):
        self.audio.play_click()
        self.stack.setCurrentWidget(self.law_page)

    def show_technical_services_page(self):
        self.audio.play_click()
        self.stack.setCurrentWidget(self.technical_page)

    def show_profile_page(self):
        self.audio.play_click()
        self.stack.setCurrentWidget(self.profile_page)

    # =========================
    # SETTINGS (GLOBAL)
    # =========================
    def open_settings(self):
        # click
        if self.audio:
            self.audio.play_click()

        # mevcut sayfayı hatırla
        self._return_widget = self.stack.currentWidget()
        self.stack.setCurrentWidget(self.settings_page)

    def close_settings(self):
        # click
        if self.audio:
            self.audio.play_click()

        # geldiğin yere dön
        if self._return_widget is not None:
            self.stack.setCurrentWidget(self._return_widget)
            self._return_widget = None
        else:
            self.stack.setCurrentWidget(self.main_menu)

    # ✅ App kapanınca DB kapansın + müzik dursun
    def closeEvent(self, event):
        try:
            if hasattr(self, "audio") and self.audio:
                self.audio.stop_music()
            if self.db:
                self.db.close()
        finally:
            super().closeEvent(event)


def run_app():
    db = bootstrap_database()
    app = QApplication(sys.argv)
    window = MainWindow(db=db)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
