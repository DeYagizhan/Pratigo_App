"""Image-backed push button widget."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QPushButton


class ImageButton(QPushButton):
    """
    Pure image-based button:
    - Uses a PNG as the whole button face.
    - No borders, no text, no ugly native button style.
    """

    def __init__(self, image_path: str | Path, parent=None):
        """Create a button that renders its face from an image file."""
        super().__init__(parent)
        self._path = Path(image_path)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFlat(True)
        self.setStyleSheet("""
            QPushButton { border: none; background: transparent; padding: 0px; }
            QPushButton:hover { background: rgba(255,255,255,18); }
            QPushButton:pressed { background: rgba(0,0,0,22); }
        """)

        self._pm = QPixmap(str(self._path)) if self._path.exists() else QPixmap()

        # default size = image size (so your exported PNG is the source of truth)
        if not self._pm.isNull():
            self.setFixedSize(self._pm.size())
            self.setIcon(QIcon(self._pm))
            self.setIconSize(QSize(self._pm.width(), self._pm.height()))
            self.setText("")
        else:
            self.setText("BUTTON")
            self.setMinimumSize(200, 60)

    def set_scale(self, w: int, h: int):
        """Optional: force a specific size (keeps icon scaled nicely)."""
        self.setFixedSize(int(w), int(h))
        if self._pm.isNull():
            return
        pm2 = self._pm.scaled(
            int(w), int(h),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.setIcon(QIcon(pm2))
        self.setIconSize(QSize(int(w), int(h)))
