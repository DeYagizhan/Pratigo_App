from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt


class LawPage(QWidget):
    """Law modülü ana ekranı."""

    def __init__(self, go_back_callback, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout()
        self.setLayout(layout)

        # Başlık
        title = QLabel("Law – Courtroom & Legal Phrases")
        title_font = title.font()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(title)

        # Açıklama
        description = QLabel(
            "This screen will help you understand and use basic phrases\n"
            "that are common in legal situations or in a courtroom."
        )
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        layout.addWidget(description)

        layout.addStretch()

        # Örnek hukuk cümleleri
        phrases = [
            "I would like to speak to a lawyer.",
            "I do not understand this contract.",
            "Can you explain this clause to me?",
            "I would like to file a complaint.",
            "I want to appeal this decision."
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
