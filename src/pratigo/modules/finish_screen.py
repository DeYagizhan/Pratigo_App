from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QProgressBar, QHBoxLayout
from PyQt6.QtCore import Qt


class FinishScreen(QWidget):
    """
    Quiz finish screen (separate page)
    Shows:
    - Passed/Failed
    - Score + percentage
    - Progress bar
    - Buttons: Retry, Back to Levels, Next Level (if available)
    """

    def __init__(self, on_retry, on_back_levels, on_next_level, audio=None, parent=None):
        super().__init__(parent)
        self.on_retry = on_retry
        self.on_back_levels = on_back_levels
        self.on_next_level = on_next_level
        self.audio = audio

        self._passed = False
        self._next_enabled = False

        layout = QVBoxLayout(self)

        self.title = QLabel("Finished")
        f = self.title.font()
        f.setPointSize(22)
        f.setBold(True)
        self.title.setFont(f)
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title)

        self.score_label = QLabel("")
        self.score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.score_label.setWordWrap(True)
        layout.addWidget(self.score_label)

        self.percent_label = QLabel("")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.percent_label)

        layout.addSpacing(8)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(True)
        self.bar.setMinimumHeight(18)

        # Minimal rounded look
        self.bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #444;
                border-radius: 8px;
                text-align: center;
                height: 18px;
            }
            QProgressBar::chunk {
                border-radius: 8px;
            }
        """)
        layout.addWidget(self.bar)

        layout.addStretch()

        # Buttons
        btn_row = QHBoxLayout()

        self.btn_retry = QPushButton("Retry")
        self.btn_back = QPushButton("Back to Levels")
        self.btn_next = QPushButton("Next Level")

        for b in (self.btn_retry, self.btn_back, self.btn_next):
            b.setMinimumHeight(42)
            btn_row.addWidget(b)

        layout.addLayout(btn_row)

        # Signals (NOT quiz options => click sound is OK)
        self.btn_retry.clicked.connect(self._retry)
        self.btn_back.clicked.connect(self._back)
        self.btn_next.clicked.connect(self._next)

        self._apply_next_state()

    def set_result(self, passed: bool, score: int, total: int, next_enabled: bool):
        self._passed = passed
        self._next_enabled = next_enabled

        pct = 0
        if total > 0:
            pct = int(round((score / total) * 100))

        if passed:
            self.title.setText("✅ Level Passed!")
            # Passed -> green chunk
            self.bar.setStyleSheet(self.bar.styleSheet() + """
                QProgressBar::chunk { background: #2ecc71; }
            """)
        else:
            self.title.setText("❌ Level Failed")
            # Failed -> red/orange chunk
            self.bar.setStyleSheet(self.bar.styleSheet() + """
                QProgressBar::chunk { background: #e74c3c; }
            """)

        self.score_label.setText(f"Score: {score} / {total}")
        self.percent_label.setText(f"Success: {pct}%")
        self.bar.setValue(pct)

        self._apply_next_state()

    def _apply_next_state(self):
        self.btn_next.setEnabled(bool(self._next_enabled))

    def _click(self):
        if self.audio:
            self.audio.play_click()

    def _retry(self):
        self._click()
        self.on_retry()

    def _back(self):
        self._click()
        self.on_back_levels()

    def _next(self):
        self._click()
        self.on_next_level()
