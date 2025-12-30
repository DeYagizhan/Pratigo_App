"""Main menu page layout and scaling."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap, QColor, QFont
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QBoxLayout,
    QLabel,
    QSizePolicy,
    QPushButton,
    QGraphicsDropShadowEffect,
)

from pratigo.core.module_registry import get_module_spec
from pratigo.ui import theme
from pratigo.ui.top_bar import TopBar
from pratigo.ui.image_button import ImageButton


class MainMenuPage(QWidget):
    """
    Clean, dedicated Main Menu screen.

    Layout:
    - TopBar (uses existing topbar assets)
    - Center area: [Mascot Reverse]  [3 Module Buttons]  [Mascot Normal]
    """

    def __init__(
        self,
        assets_dir: str | Path,
        on_medical,
        on_law,
        on_technical_services,
        open_profile=None,
        open_settings=None,
        get_avatar_path=None,
        parent=None,
    ):
        """Create the main menu page and wire callbacks."""
        super().__init__(parent)

        self._assets_dir = Path(assets_dir)

        self._on_medical = on_medical
        self._on_law = on_law
        self._on_technical = on_technical_services

        self._open_profile = open_profile
        self._open_settings = open_settings
        self._get_avatar_path = get_avatar_path

        self._pm_left: QPixmap | None = None
        self._pm_right: QPixmap | None = None

        self._build_ui()
        self._load_images()
        self._apply_layout_scaling()

    # -------------------------
    # UI
    # -------------------------
    def _build_ui(self):
        """Build the static main menu layout."""
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 18)
        root.setSpacing(14)

        # TopBar (no back button on main menu)
        self.topbar = TopBar(
            title="",
            on_back=None,
            on_open_profile=self._open_profile,
            on_open_settings=self._open_settings,
            get_avatar_path=self._get_avatar_path,
            on_logo_clicked=None,  # main menu zaten home
            parent=self,
        )
        try:
            self.topbar.set_back_visible(False)
        except Exception:
            pass
        root.addWidget(self.topbar)

        self.slogan_label = QLabel(
            "Practical English with a familiar character\nfor real life situations."
        )
        self.slogan_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.slogan_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.slogan_label.setWordWrap(True)
        self.slogan_label.setStyleSheet(f"color: {theme.MUTED};")
        root.addWidget(self.slogan_label, 0, Qt.AlignmentFlag.AlignHCenter)

        # Body row: left mascot, center buttons, right mascot
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(28)
        root.addLayout(body, 1)

        # Left mascot
        self.left_mascot = QLabel()
        self.left_mascot.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight)
        self.left_mascot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        body.addWidget(self.left_mascot, 1)

        # Center buttons column
        center_col = QVBoxLayout()
        center_col.setContentsMargins(0, 0, 0, 0)
        center_col.setSpacing(18)
        body.addLayout(center_col, 0)

        center_col.addStretch(1)

        menu_assets = self._assets_dir / "main_menu"

        self.btn_medical = ImageButton(menu_assets / get_module_spec("medical").main_menu_button_image)
        self.btn_law = ImageButton(menu_assets / get_module_spec("law").main_menu_button_image)
        self.btn_technical = ImageButton(menu_assets / get_module_spec("technical_services").main_menu_button_image)

        self.btn_medical.clicked.connect(self._on_medical)
        self.btn_law.clicked.connect(self._on_law)
        self.btn_technical.clicked.connect(self._on_technical)

        center_col.addWidget(self.btn_medical, 0, Qt.AlignmentFlag.AlignHCenter)
        center_col.addWidget(self.btn_law, 0, Qt.AlignmentFlag.AlignHCenter)
        center_col.addWidget(self.btn_technical, 0, Qt.AlignmentFlag.AlignHCenter)

        self.secondary_row = QHBoxLayout()
        self.secondary_row.setContentsMargins(0, 0, 0, 0)
        self.secondary_row.setSpacing(14)

        self.btn_profile = QPushButton("Profile")
        self.btn_settings = QPushButton("Settings")

        for b in (self.btn_profile, self.btn_settings):
            b.setObjectName("MainMenuSecondary")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self._apply_soft_shadow(b, blur=20, y=8, alpha=50)

        if callable(self._open_profile):
            self.btn_profile.clicked.connect(self._open_profile)
        else:
            self.btn_profile.setEnabled(False)

        if callable(self._open_settings):
            self.btn_settings.clicked.connect(self._open_settings)
        else:
            self.btn_settings.setEnabled(False)

        self.secondary_row.addWidget(self.btn_profile)
        self.secondary_row.addWidget(self.btn_settings)

        center_col.addLayout(self.secondary_row)

        center_col.addStretch(1)

        # Right mascot
        self.right_mascot = QLabel()
        self.right_mascot.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.right_mascot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        body.addWidget(self.right_mascot, 1)

    def _load_images(self):
        """Load mascot images for the main menu."""
        # Mascot skins
        left_path = self._assets_dir / "mascot_skins" / "mascot_main_reverse_skin.png"
        right_path = self._assets_dir / "mascot_skins" / "mascot_main_skin.png"

        self._pm_left = QPixmap(str(left_path)) if left_path.exists() else None
        self._pm_right = QPixmap(str(right_path)) if right_path.exists() else None

    def _apply_soft_shadow(self, widget: QWidget, blur: int = 22, y: int = 8, alpha: int = 55) -> None:
        """Apply a soft drop shadow to a widget."""
        if widget is None or widget.graphicsEffect() is not None:
            return
        effect = QGraphicsDropShadowEffect(widget)
        effect.setBlurRadius(int(blur))
        effect.setOffset(0, int(y))
        effect.setColor(QColor(0, 0, 0, int(alpha)))
        widget.setGraphicsEffect(effect)

    # -------------------------
    # Responsiveness / scaling
    # -------------------------
    def resizeEvent(self, event):
        """Handle resize events to rescale assets."""
        super().resizeEvent(event)
        self._apply_layout_scaling()

    def _apply_layout_scaling(self):
        """Scale mascots and buttons based on window size."""
        w = max(1, self.width())
        h = max(1, self.height())
        def clamp(value: int, min_value: int, max_value: int) -> int:
            return max(min_value, min(max_value, int(value)))

        # Button scale (based on window)
        # Aim: nice "big" buttons like in your mock
        btn_w = max(260, min(420, int(w * 0.34)))
        btn_h = max(78, min(130, int(h * 0.12)))

        self.btn_medical.set_scale(btn_w, btn_h)
        self.btn_law.set_scale(btn_w, btn_h)
        self.btn_technical.set_scale(btn_w, btn_h)

        secondary_w = clamp(int(btn_w * 0.78), 180, 380)
        secondary_h = clamp(int(btn_h * 0.60), 48, 92)
        if hasattr(self, "btn_profile") and hasattr(self, "btn_settings"):
            row_spacing = self.secondary_row.spacing()
            inline_max = max(0, btn_w - row_spacing)
            max_inline_w = inline_max // 2 if inline_max else secondary_w
            stack_vertical = max_inline_w < 160 or w < 860
            if stack_vertical:
                self.secondary_row.setDirection(QBoxLayout.Direction.TopToBottom)
                self.secondary_row.setSpacing(10)
                secondary_w = clamp(int(btn_w * 0.62), 170, 320)
            else:
                self.secondary_row.setDirection(QBoxLayout.Direction.LeftToRight)
                self.secondary_row.setSpacing(14)
                secondary_w = min(secondary_w, max_inline_w)
            self.secondary_row.setAlignment(Qt.AlignmentFlag.AlignHCenter)

            self.btn_profile.setFixedSize(secondary_w, secondary_h)
            self.btn_settings.setFixedSize(secondary_w, secondary_h)

            font_px = clamp(int(h * 0.026), 14, 24)
            font = QFont("Comic Sans MS", font_px)
            font.setBold(True)
            self.btn_profile.setFont(font)
            self.btn_settings.setFont(font)

        slogan_px = clamp(int(h * 0.032), 16, 26)
        if hasattr(self, "slogan_label"):
            slog_font = QFont("Comic Sans MS", slogan_px)
            slog_font.setBold(True)
            self.slogan_label.setFont(slog_font)
            self.slogan_label.setMaximumWidth(int(w * 0.74))

        # Mascot scale
        mascot_target_h = max(220, min(520, int(h * 0.55)))
        mascot_target_w = max(160, min(520, int(w * 0.24)))

        def set_mascot(label: QLabel, pm: QPixmap | None, flip: bool = False):
            if not pm or pm.isNull():
                label.setText("")
                return
            scaled = pm.scaled(
                QSize(mascot_target_w, mascot_target_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            label.setPixmap(scaled)

        set_mascot(self.left_mascot, self._pm_left)
        set_mascot(self.right_mascot, self._pm_right)
