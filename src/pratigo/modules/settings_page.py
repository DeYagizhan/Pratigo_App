from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap, QIcon, QFont
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QCheckBox,
    QHBoxLayout,
    QSlider,
    QSizePolicy,
)


class SettingsPage(QWidget):
    """
    Settings:
    - Music on/off + volume
    - SFX on/off + volume
    UI updated to match app design (top-left back, image title, mascot, rounded sliders).
    """

    def __init__(self, audio_manager, on_back, parent=None):
        super().__init__(parent)
        self.audio = audio_manager
        self.on_back = on_back

        # --- asset paths (relative, portable) ---
        base_dir = Path(__file__).resolve().parents[1]  # .../src/pratigo
        self._back_path = base_dir / "assets" / "topbar" / "topbar_back.png"
        self._title_path = base_dir / "assets" / "settings" / "settings_text.png"
        self._mascot_path = base_dir / "assets" / "mascot_skins" / "settings_skin.png"

        self._build_ui()
        self._wire_signals()

    # ---------------- UI ----------------
    def _build_ui(self):
        self.setStyleSheet("background: #F6F0E6;")  # soft warm background like app

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(18)

        # --- top row (Back on the left) ---
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(10)

        self.btn_back = QPushButton()
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_back.setStyleSheet(
            "QPushButton { border: none; background: transparent; padding: 0px; }"
            "QPushButton:hover { background: rgba(0,0,0,10); border-radius: 14px; }"
            "QPushButton:pressed { background: rgba(0,0,0,18); border-radius: 14px; }"
        )

        back_pm = QPixmap(str(self._back_path)) if self._back_path.exists() else QPixmap()
        if not back_pm.isNull():
            self.btn_back.setIcon(QIcon(back_pm))
            self.btn_back.setIconSize(back_pm.size())
            self.btn_back.setFixedSize(back_pm.size())
        else:
            self.btn_back.setText("Back")
            self.btn_back.setMinimumSize(120, 48)

        top_row.addWidget(self.btn_back, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        top_row.addStretch(1)
        root.addLayout(top_row)

        # --- title (image centered) ---
        self.lbl_title = QLabel()
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        title_pm = QPixmap(str(self._title_path)) if self._title_path.exists() else QPixmap()
        if not title_pm.isNull():
            # keep original size for crisp look; scale down if extremely large
            max_w = 620
            if title_pm.width() > max_w:
                title_pm = title_pm.scaledToWidth(max_w, Qt.TransformationMode.SmoothTransformation)
            self.lbl_title.setPixmap(title_pm)
            self.lbl_title.setFixedHeight(title_pm.height() + 8)
        else:
            self.lbl_title.setText("SETTINGS")
            f = self.lbl_title.font()
            f.setPointSize(32)
            f.setBold(True)
            self.lbl_title.setFont(f)
            self.lbl_title.setStyleSheet("color: #111;")

        root.addWidget(self.lbl_title)

        # --- main content row (controls left, mascot right) ---
        main_row = QHBoxLayout()
        main_row.setContentsMargins(0, 0, 0, 0)
        main_row.setSpacing(24)

        # Left: controls container (rounded white card like profile)
        self.controls_card = QWidget()
        self.controls_card.setObjectName("ControlsCard")
        self.controls_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        self.controls_card.setStyleSheet(
            """
            QWidget#ControlsCard {
                background: rgba(255,255,255,235);
                border-radius: 26px;
            }
            QLabel { color: #111; }
            """
        )

        card = QVBoxLayout(self.controls_card)
        card.setContentsMargins(26, 22, 26, 22)
        card.setSpacing(18)

        # playful-ish font (fallback safe)
        ui_font = QFont("Comic Sans MS", 12)
        ui_font.setBold(True)

        label_font = QFont(ui_font)
        label_font.setPointSize(12)

        # Music toggle
        self.chk_music = QCheckBox("Background music")
        self.chk_music.setFont(ui_font)
        self.chk_music.setChecked(bool(self.audio.music_enabled))
        self.chk_music.setStyleSheet(
            """
            QCheckBox { spacing: 12px; }
            QCheckBox::indicator {
                width: 22px; height: 22px;
                border-radius: 6px;
                border: 2px solid rgba(0,0,0,110);
                background: rgba(255,255,255,230);
            }
            QCheckBox::indicator:checked {
                background: #6D4145;
                border: 2px solid #6D4145;
            }
            """
        )
        card.addWidget(self.chk_music)

        music_row = QHBoxLayout()
        music_row.setSpacing(12)

        lbl_music = QLabel("Music volume")
        lbl_music.setFont(label_font)
        lbl_music.setMinimumWidth(140)
        music_row.addWidget(lbl_music)

        self.sld_music = QSlider(Qt.Orientation.Horizontal)
        self.sld_music.setRange(0, 100)
        self.sld_music.setValue(int(self.audio.music_volume * 100))
        self._style_slider(self.sld_music)
        music_row.addWidget(self.sld_music, 1)

        card.addLayout(music_row)

        # Divider spacing
        card.addSpacing(6)

        # SFX toggle
        self.chk_sfx = QCheckBox("Sound effects (click / success / fail)")
        self.chk_sfx.setFont(ui_font)
        self.chk_sfx.setChecked(bool(self.audio.sfx_enabled))
        self.chk_sfx.setStyleSheet(self.chk_music.styleSheet())
        card.addWidget(self.chk_sfx)

        sfx_row = QHBoxLayout()
        sfx_row.setSpacing(12)

        lbl_sfx = QLabel("SFX volume")
        lbl_sfx.setFont(label_font)
        lbl_sfx.setMinimumWidth(140)
        sfx_row.addWidget(lbl_sfx)

        self.sld_sfx = QSlider(Qt.Orientation.Horizontal)
        self.sld_sfx.setRange(0, 100)
        self.sld_sfx.setValue(int(self.audio.sfx_volume * 100))
        self._style_slider(self.sld_sfx)
        sfx_row.addWidget(self.sld_sfx, 1)

        card.addLayout(sfx_row)

        main_row.addWidget(self.controls_card, 1)

        # Right: mascot image
        self.lbl_mascot = QLabel()
        self.lbl_mascot.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_mascot.setStyleSheet("background: transparent;")

        mascot_pm = QPixmap(str(self._mascot_path)) if self._mascot_path.exists() else QPixmap()
        if not mascot_pm.isNull():
            # Scale nicely for the page
            target_w = 420
            mascot_pm = mascot_pm.scaledToWidth(target_w, Qt.TransformationMode.SmoothTransformation)
            self.lbl_mascot.setPixmap(mascot_pm)

        main_row.addWidget(self.lbl_mascot, 0)

        root.addLayout(main_row, 1)
        root.addStretch(1)

    def _style_slider(self, slider: QSlider):
        slider.setFixedHeight(36)
        slider.setStyleSheet(
            """
            QSlider::groove:horizontal {
                height: 12px;
                border-radius: 6px;
                background: rgba(0,0,0,20);
            }
            QSlider::sub-page:horizontal {
                height: 12px;
                border-radius: 6px;
                background: #6D4145;
            }
            QSlider::add-page:horizontal {
                height: 12px;
                border-radius: 6px;
                background: rgba(0,0,0,18);
            }
            QSlider::handle:horizontal {
                width: 24px;
                margin: -7px 0px;
                border-radius: 12px;
                background: #FFFFFF;
                border: 3px solid #6D4145;
            }
            QSlider::handle:horizontal:hover {
                background: rgba(255,255,255,245);
            }
            """
        )

    # ---------------- signals ----------------
    def _wire_signals(self):
        self.btn_back.clicked.connect(self._back)
        self.chk_music.stateChanged.connect(self._on_music_toggle)
        self.chk_sfx.stateChanged.connect(self._on_sfx_toggle)
        self.sld_music.valueChanged.connect(self._on_music_volume)
        self.sld_sfx.valueChanged.connect(self._on_sfx_volume)

    # ---------------- logic ----------------
    def _on_music_toggle(self, *_):
        self.audio.play_click()
        self.audio.set_music_enabled(self.chk_music.isChecked())

    def _on_sfx_toggle(self, *_):
        self.audio.play_click()
        self.audio.set_sfx_enabled(self.chk_sfx.isChecked())

    def _on_music_volume(self, value: int):
        self.audio.set_music_volume(value / 100.0)

    def _on_sfx_volume(self, value: int):
        self.audio.set_sfx_volume(value / 100.0)

    def _back(self):
        self.audio.play_click()
        self.on_back()
