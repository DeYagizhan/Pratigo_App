import sys
import os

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
from pratigo.database.bootstrap import bootstrap_database


class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()

        self.setWindowTitle("Pratigo – Practical English for Real Situations")
        self.setGeometry(200, 200, 900, 600)

        # ✅ Shared DB (bootstrap'tan gelen)
        self.db = db

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.main_menu = self._build_main_menu()
        self.medical_page = MedicalPage(
            db=self.db,
            go_back_callback=self.show_main_menu
        )
        self.law_page = LawPage(
            db=self.db,
            go_back_callback=self.show_main_menu
        )
        self.technical_page = TechnicalServicesPage(
            db=self.db,
            go_back_callback=self.show_main_menu
        )

        self.stack.addWidget(self.main_menu)
        self.stack.addWidget(self.medical_page)
        self.stack.addWidget(self.law_page)
        self.stack.addWidget(self.technical_page)

        self.show_main_menu()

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

        for btn in (btn_medical, btn_law, btn_technical):
            btn.setMinimumHeight(40)
            layout.addWidget(btn)

        layout.addStretch()

        btn_medical.clicked.connect(self.show_medical_page)
        btn_law.clicked.connect(self.show_law_page)
        btn_technical.clicked.connect(self.show_technical_services_page)

        return central_widget

    # =========================
    # SAYFA GEÇİŞLERİ
    # =========================
    def show_main_menu(self):
        self.stack.setCurrentWidget(self.main_menu)

    def show_medical_page(self):
        self.stack.setCurrentWidget(self.medical_page)

    def show_law_page(self):
        self.stack.setCurrentWidget(self.law_page)

    def show_technical_services_page(self):
        self.stack.setCurrentWidget(self.technical_page)

    # ✅ App kapanınca DB kapansın
    def closeEvent(self, event):
        try:
            if self.db:
                self.db.close()
        finally:
            super().closeEvent(event)


def run_app():
    db = bootstrap_database()   # ✅ DB hazır + seed; ayrıca DB instance döndürür
    app = QApplication(sys.argv)
    window = MainWindow(db=db)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
