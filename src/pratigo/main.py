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
    QPushButton
)
from PyQt6.QtCore import Qt

from pratigo.modules.medical_page import MedicalPage
from pratigo.modules.law_page import LawPage
from pratigo.modules.technical_services_page import TechnicalServicesPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Pratigo – Practical English for Real Situations")
        self.setGeometry(200, 200, 900, 600)

        # Uygulama ilk açıldığında ana menüyü göster
        self.create_main_menu()

    # =========================
    # ANA MENÜ SAYFASI
    # =========================
    def create_main_menu(self):
        """Ana menü ekranını oluşturur ve merkez widget olarak ayarlar."""
        central_widget = QWidget()
        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # Başlık
        title_label = QLabel("Pratigo – Practical English for Real Situations")
        title_font = title_label.font()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title_label)
        layout.addStretch()

        # 3 ana modül butonu
        btn_medical = QPushButton("Medical")
        btn_law = QPushButton("Law")
        btn_technical = QPushButton("Technical Services")

        for btn in (btn_medical, btn_law, btn_technical):
            btn.setMinimumHeight(40)
            layout.addWidget(btn)

        layout.addStretch()

        # Sinyaller
        btn_medical.clicked.connect(self.show_medical_page)
        btn_law.clicked.connect(self.show_law_page)
        btn_technical.clicked.connect(self.show_technical_services_page)

        self.setCentralWidget(central_widget)

    # =========================
    # SAYFA GEÇİŞLERİ
    # =========================
    def show_medical_page(self):
        page = MedicalPage(go_back_callback=self.create_main_menu)
        self.setCentralWidget(page)

    def show_law_page(self):
        page = LawPage(go_back_callback=self.create_main_menu)
        self.setCentralWidget(page)

    def show_technical_services_page(self):
        page = TechnicalServicesPage(go_back_callback=self.create_main_menu)
        self.setCentralWidget(page)


def run_app():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
