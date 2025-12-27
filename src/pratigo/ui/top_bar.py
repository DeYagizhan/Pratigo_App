from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import Qt, QSize, QPoint
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QPainterPath
from PyQt6.QtWidgets import QWidget, QLabel, QPushButton, QHBoxLayout, QGridLayout, QSizePolicy


def _circle_pixmap(pm: QPixmap, size: int) -> QPixmap:
    if pm.isNull():
        out = QPixmap(size, size)
        out.fill(Qt.GlobalColor.transparent)
        return out

    scaled = pm.scaled(
        QSize(size, size),
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )

    x = max(0, (scaled.width() - size) // 2)
    y = max(0, (scaled.height() - size) // 2)
    cropped = scaled.copy(x, y, size, size)

    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)

    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = QPainterPath()
    path.addEllipse(0, 0, size, size)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, cropped)
    painter.end()
    return out


class _TopBarBackground(QWidget):
    """Draw topbar_container.png scaled to full TopBar width (yellow bar full width)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pm = QPixmap()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent;")

    def set_pixmap(self, pm: QPixmap):
        self._pm = pm if pm else QPixmap()
        if not self._pm.isNull():
            self.setFixedHeight(self._pm.height())
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._pm.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        scaled = self._pm.scaled(
            self.size(),
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter.drawPixmap(0, 0, scaled)
        painter.end()


class TopBar(QWidget):
    def __init__(
        self,
        title: str = "Pratigo",
        on_back: Optional[Callable[[], None]] = None,
        on_open_profile: Optional[Callable[[], None]] = None,
        on_open_settings: Optional[Callable[[], None]] = None,
        on_logo_clicked: Optional[Callable[[], None]] = None,
        get_avatar_path: Optional[Callable[[], Optional[str]]] = None,
        get_logo_path: Optional[Callable[[], Optional[str]]] = None,
        get_topbar_assets: Optional[Callable[[], dict]] = None,
        parent=None,
    ):
        super().__init__(parent)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("background: transparent;")

        self._on_back = on_back
        self._on_open_profile = on_open_profile
        self._on_open_settings = on_open_settings
        self._on_logo_clicked = on_logo_clicked
        self._get_avatar_path = get_avatar_path

        assets_dir = Path(__file__).resolve().parents[1] / "assets" / "topbar"
        self._container_path = assets_dir / "topbar_container.png"
        self._back_path = assets_dir / "topbar_back.png"
        self._logo_path = assets_dir / "topbar_app_logo.png"
        self._gear_path = assets_dir / "topbar_gear.png"

        if callable(get_topbar_assets):
            try:
                d = get_topbar_assets() or {}
                self._container_path = Path(d.get("container", self._container_path))
                self._back_path = Path(d.get("back", self._back_path))
                self._logo_path = Path(d.get("logo", self._logo_path))
                self._gear_path = Path(d.get("gear", self._gear_path))
            except Exception:
                pass

        # background (yellow bar full width)
        self._bg = _TopBarBackground(self)
        container_pm = QPixmap(str(self._container_path)) if self._container_path.exists() else QPixmap()
        self._bg.set_pixmap(container_pm)
        self.setFixedHeight(self._bg.height())

        # layout inside bg: [left padded area] [logo centered] [right padded area]
        grid = QGridLayout(self._bg)
        grid.setContentsMargins(18, 10, 18, 10)
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(0)
        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 0)

        # LEFT WRAP (will be padded to match right overlay width)
        self._left_wrap = QWidget(self._bg)
        self._left_wrap.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._left_wrap.setStyleSheet("background: transparent;")
        left_layout = QHBoxLayout(self._left_wrap)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self.btn_back = QPushButton(self._left_wrap)
        self.btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_back.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_back.setStyleSheet("QPushButton { border:none; background:transparent; }")
        self.btn_back.clicked.connect(self._handle_back)

        back_pm = QPixmap(str(self._back_path)) if self._back_path.exists() else QPixmap()
        if not back_pm.isNull():
            self.btn_back.setIcon(QIcon(back_pm))
            self.btn_back.setIconSize(back_pm.size())
            self.btn_back.setFixedSize(back_pm.size())
        else:
            self.btn_back.setText("BACK")
            self.btn_back.setMinimumSize(90, 42)

        if not callable(self._on_back):
            self.btn_back.hide()

        left_layout.addWidget(self.btn_back)
        grid.addWidget(self._left_wrap, 0, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # CENTER LOGO
        self.btn_logo = QPushButton(self._bg)
        self.btn_logo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_logo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_logo.setStyleSheet("QPushButton { border:none; background:transparent; }")
        self.btn_logo.clicked.connect(self._handle_logo)

        logo_pm = QPixmap(str(self._logo_path)) if self._logo_path.exists() else QPixmap()
        if logo_pm.isNull() and callable(get_logo_path):
            try:
                p = get_logo_path()
                if p and Path(p).exists():
                    logo_pm = QPixmap(str(Path(p)))
            except Exception:
                pass

        self._fallback_title_label: Optional[QLabel] = None
        if not logo_pm.isNull():
            self.btn_logo.setIcon(QIcon(logo_pm))
            self.btn_logo.setIconSize(logo_pm.size())
            self.btn_logo.setFixedSize(logo_pm.size())
            grid.addWidget(self.btn_logo, 0, 1, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
        else:
            self._fallback_title_label = QLabel(title or "Pratigo", self._bg)
            self._fallback_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._fallback_title_label.setStyleSheet(
                "QLabel { font-size: 28px; font-weight: 900; color: #6D4145; background: transparent; }"
            )
            grid.addWidget(self._fallback_title_label, 0, 1, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)

        # RIGHT PAD (empty, fixed width = left wrap width = reserve for overlay)
        self._right_pad = QWidget(self._bg)
        self._right_pad.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._right_pad.setStyleSheet("background: transparent;")
        self._right_pad.setFixedWidth(0)
        grid.addWidget(self._right_pad, 0, 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # outer layout: only bg (do not add overlay widget into any layout)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._bg)

        # OVERLAY RIGHT (avatar + gear) — NOT inside container, no white box
        self._floating_right = QWidget(self)
        self._floating_right.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._floating_right.setStyleSheet("background: transparent;")

        float_layout = QHBoxLayout(self._floating_right)
        float_layout.setContentsMargins(0, 0, 0, 0)
        float_layout.setSpacing(12)
        float_layout.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.btn_avatar = QPushButton(self._floating_right)
        self.btn_avatar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_avatar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_avatar.setStyleSheet("QPushButton { border:none; background:transparent; }")
        self.btn_avatar.clicked.connect(self._handle_profile)

        self.btn_gear = QPushButton(self._floating_right)
        self.btn_gear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_gear.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_gear.setStyleSheet("QPushButton { border:none; background:transparent; }")
        self.btn_gear.clicked.connect(self._handle_settings)

        gear_pm = QPixmap(str(self._gear_path)) if self._gear_path.exists() else QPixmap()
        if not gear_pm.isNull():
            self.btn_gear.setIcon(QIcon(gear_pm))
            self.btn_gear.setIconSize(gear_pm.size())
            self.btn_gear.setFixedSize(gear_pm.size())
        else:
            self.btn_gear.setText("⚙")
            self.btn_gear.setMinimumSize(44, 44)

        float_layout.addWidget(self.btn_avatar)
        float_layout.addWidget(self.btn_gear)
        self._floating_right.show()

        self.refresh_avatar()
        self._position_floating_right()
        self._sync_side_padding()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_floating_right()
        self._sync_side_padding()

    def _position_floating_right(self):
        pad_right = 18
        self._floating_right.adjustSize()
        w = self._floating_right.sizeHint().width()
        h = self._floating_right.sizeHint().height()
        x = max(0, self.width() - pad_right - w)
        y = max(0, (self.height() - h) // 2)
        self._floating_right.move(QPoint(x, y))

    def _sync_side_padding(self):
        # Reserve space so logo stays centered on the PAGE (window),
        # and overlay never overlaps logo.
        pad_right = 18
        overlay_w = self._floating_right.sizeHint().width() + pad_right

        left_content_w = 0
        if self.btn_back.isVisible():
            left_content_w = self.btn_back.sizeHint().width()

        side_w = max(left_content_w, overlay_w)
        self._left_wrap.setFixedWidth(side_w)
        self._right_pad.setFixedWidth(side_w)

    def refresh_avatar(self):
        path = None
        if callable(self._get_avatar_path):
            try:
                path = self._get_avatar_path()
            except Exception:
                path = None

        AVA_SIZE = 128

        if path:
            p = Path(path)
            if p.exists():
                pm = QPixmap(str(p))
                if not pm.isNull():
                    circ = _circle_pixmap(pm, AVA_SIZE)
                    self.btn_avatar.setIcon(QIcon(circ))
                    self.btn_avatar.setIconSize(QSize(AVA_SIZE, AVA_SIZE))
                    self.btn_avatar.setFixedSize(QSize(AVA_SIZE, AVA_SIZE))
                    self.btn_avatar.setText("")
                    self._floating_right.adjustSize()
                    self._position_floating_right()
                    self._sync_side_padding()
                    return

        self.btn_avatar.setIcon(QIcon())
        self.btn_avatar.setText("")
        self.btn_avatar.setFixedSize(QSize(AVA_SIZE, AVA_SIZE))
        self._floating_right.adjustSize()
        self._position_floating_right()
        self._sync_side_padding()

    def set_back_visible(self, visible: bool):
        self.btn_back.setVisible(bool(visible))
        self._sync_side_padding()

    def set_back_enabled(self, enabled: bool):
        self.btn_back.setEnabled(bool(enabled))

    def _handle_back(self):
        if callable(self._on_back):
            self._on_back()

    def _handle_profile(self):
        if callable(self._on_open_profile):
            self._on_open_profile()

    def _handle_settings(self):
        if callable(self._on_open_settings):
            self._on_open_settings()

    def _handle_logo(self):
        if callable(self._on_logo_clicked):
            self._on_logo_clicked()
