from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt


class TechnicalServicesPage(QWidget):
    """Technical Services modülü ana ekranı."""

    def __init__(self, go_back_callback, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout()
        self.setLayout(layout)

        # Başlık
        title = QLabel("Technical Services – Home & Auto Problems")
        title_font = title.font()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)

        # Açıklama
        description = QLabel(
            "This screen will help you describe technical problems at home\n"
            "or with your car when talking to a mechanic or technician."
        )
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)

        layout.addStretch()

        # Örnek teknik servis cümleleri
        phrases = [
            "There is a leak under the sink.",
            "The washing machine is making a strange noise.",
            "The air conditioner is not cooling properly.",
            "My car engine light is on.",
            "The brakes feel weak when I press the pedal."
        ]

        for text in phrases:
            phrase_label = QLabel("• " + text)
            phrase_label.setWordWrap(True)
            layout.addWidget(phrase_label)

        layout.addStretch()

        # Geri dön butonu
        back_button = QPushButton("Back to Main Menu")
        back_button.setMinimumHeight(35)
        back_button.clicked.connect(go_back_callback)

        layout.addWidget(back_button)
        layout.addStretch()
