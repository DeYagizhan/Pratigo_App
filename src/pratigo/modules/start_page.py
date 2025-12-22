from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt


class StartPage(QWidget):
    """
    Simple Start/Splash screen:
    - App-like first impression
    - Keeps main menu separate
    """

    def __init__(self, on_start, audio=None, parent=None):
        super().__init__(parent)
        self.on_start = on_start
        self.audio = audio

        layout = QVBoxLayout(self)

        title = QLabel("PRATIGO")
        f = title.font()
        f.setPointSize(28)
        f.setBold(True)
        title.setFont(f)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Practical English for Real Situations\nMedical • Law • Technical Services")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        layout.addStretch()

        start_btn = QPushButton("Start")
        start_btn.setMinimumHeight(45)
        layout.addWidget(start_btn)

        layout.addStretch()

        start_btn.clicked.connect(self._handle_start)

    def _handle_start(self):
        if self.audio:
            self.audio.play_click()
        self.on_start()
