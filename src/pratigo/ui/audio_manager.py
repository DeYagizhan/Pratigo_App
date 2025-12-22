from pathlib import Path

from PyQt6.QtCore import QObject, QUrl, QSettings
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimedia import QSoundEffect


class AudioManager(QObject):
    """
    AudioManager (single source of truth)
    - Background music (loop)
    - UI sound effects (click, correct, fail, success, lose)
    - Settings persisted via QSettings
    """

    def __init__(self, assets_dir: Path, parent=None):
        super().__init__(parent)

        self.assets_dir = assets_dir
        self.settings = QSettings("PratigoTeam", "PratigoApp")

        # Settings defaults
        self.music_enabled = self.settings.value("music_enabled", True, type=bool)
        self.sfx_enabled = self.settings.value("sfx_enabled", True, type=bool)
        self.music_volume = self.settings.value("music_volume", 0.35, type=float)  # 0..1
        self.sfx_volume = self.settings.value("sfx_volume", 0.50, type=float)      # 0..1

        # --- Background Music ---
        self.audio_output = QAudioOutput()
        self.audio_output.setVolume(self.music_volume)

        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.audio_output)
        self.player.mediaStatusChanged.connect(self._on_media_status)

        self.bgm_path = self.assets_dir / "audio" / "bgm.mp3"
        if self.bgm_path.exists():
            self.player.setSource(QUrl.fromLocalFile(str(self.bgm_path)))

        # --- SFX ---
        self.sfx_click = self._create_sfx("click.wav")
        self.sfx_correct = self._create_sfx("correct.wav")
        self.sfx_fail = self._create_sfx("fail.wav")
        self.sfx_success = self._create_sfx("success.wav")
        self.sfx_lose = self._create_sfx("lose.wav")

    def _create_sfx(self, filename: str) -> QSoundEffect:
        sfx = QSoundEffect()
        sfx_path = self.assets_dir / "audio" / filename
        if sfx_path.exists():
            sfx.setSource(QUrl.fromLocalFile(str(sfx_path)))
        sfx.setVolume(self.sfx_volume)
        return sfx

    def _on_media_status(self, status):
        # Loop music when it ends
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.player.setPosition(0)
            if self.music_enabled:
                self.player.play()

    # ---------------------------
    # Public API
    # ---------------------------
    def start_music(self):
        if self.music_enabled and self.bgm_path.exists():
            self.player.play()

    def stop_music(self):
        self.player.stop()

    # UI click (ALL buttons except quiz options)
    def play_click(self):
        if self.sfx_enabled:
            self.sfx_click.play()

    # Quiz answer feedback
    def play_correct(self):
        if self.sfx_enabled:
            self.sfx_correct.play()

    def play_fail(self):
        if self.sfx_enabled:
            self.sfx_fail.play()

    # Quiz result feedback
    def play_success(self):
        if self.sfx_enabled:
            self.sfx_success.play()

    def play_lose(self):
        if self.sfx_enabled:
            self.sfx_lose.play()

    # ---------------------------
    # Settings update
    # ---------------------------
    def set_music_enabled(self, enabled: bool):
        self.music_enabled = enabled
        self.settings.setValue("music_enabled", enabled)
        if enabled:
            self.start_music()
        else:
            self.stop_music()

    def set_sfx_enabled(self, enabled: bool):
        self.sfx_enabled = enabled
        self.settings.setValue("sfx_enabled", enabled)

    def set_music_volume(self, volume: float):
        volume = max(0.0, min(1.0, volume))
        self.music_volume = volume
        self.settings.setValue("music_volume", volume)
        self.audio_output.setVolume(volume)

    def set_sfx_volume(self, volume: float):
        volume = max(0.0, min(1.0, volume))
        self.sfx_volume = volume
        self.settings.setValue("sfx_volume", volume)

        self.sfx_click.setVolume(volume)
        self.sfx_correct.setVolume(volume)
        self.sfx_fail.setVolume(volume)
        self.sfx_success.setVolume(volume)
        self.sfx_lose.setVolume(volume)
