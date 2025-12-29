import os
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QProgressBar, QHBoxLayout, QFrame
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QGraphicsDropShadowEffect

# Try to reduce Qt multimedia ffmpeg spam (best if in main.py before Qt init)
os.environ.setdefault("QT_LOGGING_RULES", "qt.multimedia.ffmpeg=false")


def _clamp(v: int, mn: int, mx: int) -> int:
    return max(mn, min(mx, v))


def _shadow(w, blur=26, y=10, alpha=55):
    try:
        if w.graphicsEffect() is not None:
            return
        eff = QGraphicsDropShadowEffect(w)
        eff.setBlurRadius(int(blur))
        eff.setOffset(0, int(y))
        eff.setColor(QColor(0, 0, 0, int(alpha)))
        w.setGraphicsEffect(eff)
    except Exception:
        pass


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
        self._style_key = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(16)

        # Main card
        self.card = QFrame()
        self.card.setObjectName("FinishCard")
        self.card.setStyleSheet("""
            QFrame#FinishCard{
                background: rgba(255,255,255,0.85);
                border-radius: 22px;
            }
        """)
        _shadow(self.card, blur=34, y=12, alpha=55)

        c = QVBoxLayout(self.card)
        c.setContentsMargins(28, 26, 28, 26)
        c.setSpacing(12)

        self.title = QLabel("Finished")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet("background: transparent; font-size: 26px; font-weight: 900;")
        c.addWidget(self.title)

        self.score_label = QLabel("")
        self.score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.score_label.setWordWrap(True)
        self.score_label.setStyleSheet("background: transparent; font-size: 18px; font-weight: 900;")
        c.addWidget(self.score_label)

        self.percent_label = QLabel("")
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.percent_label.setStyleSheet("background: transparent; font-size: 16px; font-weight: 900;")
        c.addWidget(self.percent_label)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setMinimumHeight(18)
        self.bar.setStyleSheet("""
            QProgressBar { background: rgba(255,255,255,0.70); border-radius: 9px; }
            QProgressBar::chunk { background: #E56B4A; border-radius: 9px; }
        """)
        c.addWidget(self.bar)

        layout.addWidget(self.card, 0, Qt.AlignmentFlag.AlignHCenter)

        # Buttons row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(14)

        self.btn_retry = QPushButton("Retry")
        self.btn_back = QPushButton("Back to Levels")
        self.btn_next = QPushButton("Next Level")

        for b in (self.btn_retry, self.btn_back, self.btn_next):
            b.setMinimumHeight(52)
            _shadow(b, blur=22, y=8, alpha=55)

        self.btn_retry.setStyleSheet("""
            QPushButton { border:none; background:#F6D46B; border-radius:18px; padding:12px 16px; font-size:16px; font-weight:900; }
        """)
        self.btn_back.setStyleSheet("""
            QPushButton { border:none; background:rgba(255,255,255,0.92); border-radius:18px; padding:12px 16px; font-size:16px; font-weight:900; }
        """)
        self.btn_next.setStyleSheet("""
            QPushButton { border:none; background:#8ED8A2; border-radius:18px; padding:12px 16px; font-size:16px; font-weight:900; }
            QPushButton:disabled { background: rgba(255,255,255,0.60); }
        """)

        btn_row.addWidget(self.btn_retry)
        btn_row.addWidget(self.btn_back)
        btn_row.addWidget(self.btn_next)

        layout.addLayout(btn_row)
        layout.addStretch(1)

        # Signals
        self.btn_retry.clicked.connect(self._retry)
        self.btn_back.clicked.connect(self._back)
        self.btn_next.clicked.connect(self._next)

        self._apply_next_state()
        self._apply_scaling()

    def set_result(self, passed: bool, score: int, total: int, next_enabled: bool):
        self._passed = passed
        self._next_enabled = next_enabled

        pct = 0
        if total > 0:
            pct = int(round((score / total) * 100))

        if passed:
            self.title.setText("✅ Level Passed!")
            self.bar.setStyleSheet("""
                QProgressBar { background: rgba(255,255,255,0.70); border-radius: 9px; }
                QProgressBar::chunk { background: #7BCB8C; border-radius: 9px; }
            """)
        else:
            self.title.setText("❌ Level Failed")
            self.bar.setStyleSheet("""
                QProgressBar { background: rgba(255,255,255,0.70); border-radius: 9px; }
                QProgressBar::chunk { background: #B35A55; border-radius: 9px; }
            """)

        self.score_label.setText(f"Score: {score} / {total}")
        self.percent_label.setText(f"Success: {pct}%")
        self.bar.setValue(pct)

        self._apply_next_state()
        self._apply_scaling()

    def _apply_next_state(self):
        # IMPORTANT: failed -> hide completely
        self.btn_next.setVisible(bool(self._passed))
        self.btn_next.setEnabled(bool(self._passed and self._next_enabled))

    def _apply_scaling(self):
        w = max(1, self.width())
        h = max(1, self.height())
        key = (w, h)
        if self._style_key == key:
            return
        self._style_key = key

        card_w = _clamp(int(w * 0.60), 520, 860)
        self.card.setFixedWidth(card_w)

        title_px = _clamp(int(h * 0.040), 22, 38)
        score_px = _clamp(int(h * 0.026), 16, 24)
        pct_px = _clamp(int(h * 0.022), 14, 20)

        self.title.setStyleSheet(f"background: transparent; font-size: {title_px}px; font-weight: 900;")
        self.score_label.setStyleSheet(f"background: transparent; font-size: {score_px}px; font-weight: 900;")
        self.percent_label.setStyleSheet(f"background: transparent; font-size: {pct_px}px; font-weight: 900;")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_scaling()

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
