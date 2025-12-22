from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QCheckBox, QHBoxLayout, QSlider
from PyQt6.QtCore import Qt


class SettingsPage(QWidget):
    """
    Settings:
    - Music on/off + volume
    - SFX on/off + volume
    """

    def __init__(self, audio_manager, on_back, parent=None):
        super().__init__(parent)
        self.audio = audio_manager
        self.on_back = on_back

        layout = QVBoxLayout(self)

        title = QLabel("Settings")
        f = title.font()
        f.setPointSize(18)
        f.setBold(True)
        title.setFont(f)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        layout.addStretch()

        # Music toggle
        self.chk_music = QCheckBox("Background music")
        self.chk_music.setChecked(self.audio.music_enabled)
        layout.addWidget(self.chk_music)

        music_vol_row = QHBoxLayout()
        music_vol_row.addWidget(QLabel("Music volume"))
        self.sld_music = QSlider(Qt.Orientation.Horizontal)
        self.sld_music.setRange(0, 100)
        self.sld_music.setValue(int(self.audio.music_volume * 100))
        music_vol_row.addWidget(self.sld_music)
        layout.addLayout(music_vol_row)

        layout.addSpacing(12)

        # SFX toggle
        self.chk_sfx = QCheckBox("Sound effects (click / success / fail)")
        self.chk_sfx.setChecked(self.audio.sfx_enabled)
        layout.addWidget(self.chk_sfx)

        sfx_vol_row = QHBoxLayout()
        sfx_vol_row.addWidget(QLabel("SFX volume"))
        self.sld_sfx = QSlider(Qt.Orientation.Horizontal)
        self.sld_sfx.setRange(0, 100)
        self.sld_sfx.setValue(int(self.audio.sfx_volume * 100))
        sfx_vol_row.addWidget(self.sld_sfx)
        layout.addLayout(sfx_vol_row)

        layout.addStretch()

        back_btn = QPushButton("Back")
        back_btn.setMinimumHeight(40)
        layout.addWidget(back_btn)

        # Signals
        self.chk_music.stateChanged.connect(self._on_music_toggle)
        self.chk_sfx.stateChanged.connect(self._on_sfx_toggle)
        self.sld_music.valueChanged.connect(self._on_music_volume)
        self.sld_sfx.valueChanged.connect(self._on_sfx_volume)
        back_btn.clicked.connect(self._back)

    def _on_music_toggle(self):
        self.audio.play_click()
        self.audio.set_music_enabled(self.chk_music.isChecked())

    def _on_sfx_toggle(self):
        self.audio.play_click()
        self.audio.set_sfx_enabled(self.chk_sfx.isChecked())

    def _on_music_volume(self, value: int):
        self.audio.set_music_volume(value / 100.0)

    def _on_sfx_volume(self, value: int):
        self.audio.set_sfx_volume(value / 100.0)

    def _back(self):
        self.audio.play_click()
        self.on_back()
