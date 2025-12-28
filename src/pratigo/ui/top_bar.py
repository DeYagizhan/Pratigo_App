from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import Qt, QSize, QRect
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QPainterPath, QPen, QColor
from PyQt6.QtWidgets import QWidget, QPushButton, QHBoxLayout, QSizePolicy


# ----------------- helpers -----------------

def _circle_pixmap(pm: QPixmap, size: int) -> QPixmap:
    if pm.isNull():
        out = QPixmap(size, size)
        out.fill(Qt.GlobalColor.transparent)
        return out

    src = pm.scaled(
        size, size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation
    )

    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)

    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    path = QPainterPath()
    path.addEllipse(0, 0, size, size)
    painter.setClipPath(path)

    x = (size - src.width()) // 2
    y = (size - src.height()) // 2
    painter.drawPixmap(x, y, src)

    painter.setClipping(False)
    pen = QPen(QColor(0, 0, 0, 30))
    pen.setWidth(2)
    painter.setPen(pen)
    painter.drawEllipse(1, 1, size - 2, size - 2)

    painter.end()
    return out


def _default_avatar_pixmap(size: int) -> QPixmap:
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)

    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    bg = QColor(240, 240, 245, 255)
    p.setBrush(bg)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(0, 0, size, size)

    glyph = QColor(120, 120, 135, 190)
    p.setBrush(glyph)

    head_r = int(size * 0.18)
    head_cx = size // 2
    head_cy = int(size * 0.38)
    p.drawEllipse(head_cx - head_r, head_cy - head_r, head_r * 2, head_r * 2)

    body_w = int(size * 0.52)
    body_h = int(size * 0.30)
    body_x = (size - body_w) // 2
    body_y = int(size * 0.55)
    p.drawRoundedRect(body_x, body_y, body_w, body_h, int(size * 0.18), int(size * 0.18))

    p.end()
    return out


# ----------------- TopBar -----------------

class TopBar(QWidget):
    """
    Draws the TOPBAR container PNG as background.
    Places:
      - Back (LEFT)
      - Logo (CENTER, truly centered)
      - Avatar + Gear (RIGHT)
    """

    def __init__(
        self,
        title: str = "Pratigo",
        on_back: Optional[Callable[[], None]] = None,
        on_open_profile: Optional[Callable[[], None]] = None,
        on_open_settings: Optional[Callable[[], None]] = None,
        on_logo_clicked: Optional[Callable[[], None]] = None,
        get_avatar_path: Optional[Callable[[], Optional[str]]] = None,
        get_logo_path: Optional[Callable[[], Optional[str]]] = None,
        parent=None,
    ):
        super().__init__(parent)

        self._title = title
        self._on_back = on_back
        self._on_open_profile = on_open_profile
        self._on_open_settings = on_open_settings
        self._on_logo_clicked = on_logo_clicked
        self._get_avatar_path = get_avatar_path
        self._get_logo_path = get_logo_path

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(110)

        base = Path(__file__).resolve().parents[1]  # src/pratigo
        assets = base / "assets" / "topbar"

        # ✅ EXACT FILES YOU LISTED
        self._container_path = assets / "topbar_container.png"
        self._back_path = assets / "topbar_back.png"
        self._gear_path = assets / "topbar_gear.png"
        self._default_logo_path = assets / "topbar_app_logo.png"

        self._bg_pixmap = QPixmap(str(self._container_path)) if self._container_path.exists() else QPixmap()

        # ---- buttons ----
        def _btn():
            b = QPushButton()
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setStyleSheet("QPushButton{border:none;background:transparent;padding:0px;}")
            return b

        self.btn_back = _btn()
        self.btn_back.clicked.connect(self._handle_back)

        self.btn_logo = _btn()
        self.btn_logo.clicked.connect(self._handle_logo)

        self.btn_avatar = _btn()
        self.btn_avatar.clicked.connect(self._handle_profile)

        self.btn_gear = _btn()
        self.btn_gear.clicked.connect(self._handle_settings)

        # ---- layout (TRUE centering via equal side slots) ----
        root = QHBoxLayout(self)
        root.setContentsMargins(22, 10, 22, 10)
        root.setSpacing(0)

        self._left_slot = QWidget()
        self._left_slot.setStyleSheet("background:transparent;")
        l = QHBoxLayout(self._left_slot)
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(0)
        l.addWidget(self.btn_back, 0, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)

        self._center_slot = QWidget()
        self._center_slot.setStyleSheet("background:transparent;")
        c = QHBoxLayout(self._center_slot)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(0)
        c.addWidget(self.btn_logo, 0, Qt.AlignmentFlag.AlignCenter)

        self._right_slot = QWidget()
        self._right_slot.setStyleSheet("background:transparent;")
        r = QHBoxLayout(self._right_slot)
        r.setContentsMargins(0, 0, 0, 0)
        r.setSpacing(12)
        r.addWidget(self.btn_avatar, 0, Qt.AlignmentFlag.AlignVCenter)
        r.addWidget(self.btn_gear, 0, Qt.AlignmentFlag.AlignVCenter)

        root.addWidget(self._left_slot, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(self._center_slot, 1)  # expands
        root.addWidget(self._right_slot, 0, Qt.AlignmentFlag.AlignVCenter)

        self._apply_icons_scaled()

    # ---- paint ----
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if not self._bg_pixmap.isNull():
            p.drawPixmap(QRect(0, 0, self.width(), self.height()), self._bg_pixmap)
        else:
            p.fillRect(self.rect(), QColor("#FFF5C4"))
        p.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_icons_scaled()

    def showEvent(self, event):
        super().showEvent(event)
        self._apply_icons_scaled()

    # ---- scaling + true centering ----
    def _apply_icons_scaled(self):
        h = max(110, self.height())

        # ✅ sizes (bigger gear)
        back_h = int(h * 0.55)
        logo_h = int(h * 0.60)
        avatar_size = max(44, min(150, int(h * 0.72)))
        gear_h = int(h * 0.70)  # bigger than before

        # Back (MUST be your png)
        back_pm = QPixmap(str(self._back_path)) if self._back_path.exists() else QPixmap()
        if not back_pm.isNull():
            back_scaled = back_pm.scaledToHeight(back_h, Qt.TransformationMode.SmoothTransformation)
            self.btn_back.setIcon(QIcon(back_scaled))
            self.btn_back.setIconSize(back_scaled.size())
            self.btn_back.setFixedSize(back_scaled.size())
            self.btn_back.setText("")
        else:
            # if still not found, show text (but now it SHOULD be found)
            self.btn_back.setText("BACK")
            self.btn_back.setStyleSheet(
                "QPushButton{border:none;background:transparent;color:#000;font-weight:900;font-size:18px;}"
            )
            self.btn_back.setFixedSize(120, 60)

        # Logo
        logo_pm = QPixmap()
        if callable(self._get_logo_path):
            try:
                lp = self._get_logo_path()
                if lp and Path(lp).exists():
                    logo_pm = QPixmap(str(lp))
            except Exception:
                pass
        if logo_pm.isNull() and self._default_logo_path.exists():
            logo_pm = QPixmap(str(self._default_logo_path))

        if not logo_pm.isNull():
            logo_scaled = logo_pm.scaledToHeight(logo_h, Qt.TransformationMode.SmoothTransformation)
            self.btn_logo.setIcon(QIcon(logo_scaled))
            self.btn_logo.setIconSize(logo_scaled.size())
            self.btn_logo.setFixedSize(logo_scaled.size())
            self.btn_logo.setText("")
        else:
            self.btn_logo.setText(self._title or "Pratigo")
            self.btn_logo.setStyleSheet(
                "QPushButton{border:none;background:transparent;color:#5D4037;font-size:34px;font-weight:900;}"
            )
            self.btn_logo.setFixedSize(360, 70)

        # Gear (MUST be your png, bigger)
        gear_pm = QPixmap(str(self._gear_path)) if self._gear_path.exists() else QPixmap()
        if not gear_pm.isNull():
            gear_scaled = gear_pm.scaledToHeight(gear_h, Qt.TransformationMode.SmoothTransformation)
            self.btn_gear.setIcon(QIcon(gear_scaled))
            self.btn_gear.setIconSize(gear_scaled.size())
            self.btn_gear.setFixedSize(gear_scaled.size())
            self.btn_gear.setText("")
        else:
            self.btn_gear.setText("⚙")
            self.btn_gear.setFixedSize(70, 70)

        # Avatar
        self.refresh_avatar(avatar_size)

        # ✅ TRUE CENTER: make left/right slots equal width
        left_w = self._left_slot.sizeHint().width()
        right_w = self._right_slot.sizeHint().width()
        side = max(left_w, right_w)
        self._left_slot.setFixedWidth(side)
        self._right_slot.setFixedWidth(side)

    # ---- public API ----
    def refresh_avatar(self, forced_size: Optional[int] = None):
        h = max(110, self.height())
        size = forced_size if forced_size is not None else int(h * 0.72)
        size = max(44, min(150, int(size)))

        path = None
        if callable(self._get_avatar_path):
            try:
                path = self._get_avatar_path()
            except Exception:
                path = None

        pm_final = None
        if path and Path(path).exists():
            pm = QPixmap(path)
            if not pm.isNull():
                pm_final = _circle_pixmap(pm, size)

        if pm_final is None:
            pm_final = _default_avatar_pixmap(size)

        self.btn_avatar.setIcon(QIcon(pm_final))
        self.btn_avatar.setIconSize(QSize(size, size))
        self.btn_avatar.setFixedSize(size, size)
        self.btn_avatar.setText("")

    def set_back_visible(self, visible: bool):
        self.btn_back.setVisible(visible)

    # ---- handlers ----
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
