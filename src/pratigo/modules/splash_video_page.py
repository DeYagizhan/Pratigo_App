from pathlib import Path

from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtMultimedia import QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget


class SplashVideoPage(QWidget):
    """
    Plays an intro video once, then auto-navigates to main menu.
    Audio rule:
    - While splash is playing: background music must NOT play
    - When splash ends: background music resumes
    """

    def __init__(self, assets_dir: Path, on_finished, audio_manager=None, parent=None):
        super().__init__(parent)
        self.assets_dir = assets_dir
        self.on_finished = on_finished
        self.audio = audio_manager

        self.setObjectName("SplashVideoPage")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Video widget (full page)
        self.video_widget = QVideoWidget()
        layout.addWidget(self.video_widget)

        # Media player (video)
        self.player = QMediaPlayer(self)
        self.player.setVideoOutput(self.video_widget)

        self.video_audio = QAudioOutput(self)
        self.player.setAudioOutput(self.video_audio)

        self.player.mediaStatusChanged.connect(self._on_media_status)

        # Video path
        self.video_path = self.assets_dir / "intro" / "intro.mp4"

        # If video missing, fallback immediately
        if not self.video_path.exists():
            QTimer.singleShot(0, self._finish)

    def showEvent(self, event):
        super().showEvent(event)

        # Stop background music while splash runs
        if self.audio:
            self.audio.stop_music()

        # Start video
        if self.video_path.exists():
            self.player.setSource(QUrl.fromLocalFile(str(self.video_path)))
            self.player.play()
        else:
            self._finish()

    def _on_media_status(self, status):
        # EndOfMedia -> finish
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self._finish()

    def _finish(self):
        # Ensure player stops
        try:
            self.player.stop()
        except Exception:
            pass

        # Resume background music after splash
        if self.audio:
            self.audio.start_music()

        # Navigate to main menu
        self.on_finished()
