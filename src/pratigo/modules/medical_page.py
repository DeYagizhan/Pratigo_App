from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt


class MedicalPage(QWidget):
    """Medical modülü ana ekranı."""

    def __init__(self, go_back_callback, parent=None):
        """
        go_back_callback: Ana menüye dönmek için çağrılacak fonksiyon
                          (MainWindow.create_main_menu)
        """
        super().__init__(parent)

        layout = QVBoxLayout()
        self.setLayout(layout)

        # Başlık
        title = QLabel("Medical – Emergency Phrases")
        title_font = title.font()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)

        # Açıklama
        description = QLabel(
            "This screen will help you explain urgent medical problems to a doctor.\n"
            "You can start by learning some key emergency sentences."
        )
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)

        layout.addStretch()

        # Örnek acil durum cümleleri
        phrases = [
            "I have a sharp pain here.",
            "I have difficulty breathing.",
            "I am allergic to penicillin.",
            "I have been feeling sick for two days.",
            "I need to see a doctor urgently."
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
