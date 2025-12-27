from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
)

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
        root.addWidget(self.topbar)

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

        self.btn_medical = ImageButton(menu_assets / "medical_button.png")
        self.btn_law = ImageButton(menu_assets / "law_button.png")
        self.btn_technical = ImageButton(menu_assets / "technical_services_button.png")

        self.btn_medical.clicked.connect(self._on_medical)
        self.btn_law.clicked.connect(self._on_law)
        self.btn_technical.clicked.connect(self._on_technical)

        center_col.addWidget(self.btn_medical, 0, Qt.AlignmentFlag.AlignHCenter)
        center_col.addWidget(self.btn_law, 0, Qt.AlignmentFlag.AlignHCenter)
        center_col.addWidget(self.btn_technical, 0, Qt.AlignmentFlag.AlignHCenter)

        center_col.addStretch(1)

        # Right mascot
        self.right_mascot = QLabel()
        self.right_mascot.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.right_mascot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        body.addWidget(self.right_mascot, 1)

    def _load_images(self):
        # Mascot skins
        left_path = self._assets_dir / "mascot_skins" / "mascot_main_reverse_skin.png"
        right_path = self._assets_dir / "mascot_skins" / "mascot_main_skin.png"

        self._pm_left = QPixmap(str(left_path)) if left_path.exists() else None
        self._pm_right = QPixmap(str(right_path)) if right_path.exists() else None

    # -------------------------
    # Responsiveness / scaling
    # -------------------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_layout_scaling()

    def _apply_layout_scaling(self):
        """
        - Keeps mascots visually balanced.
        - Keeps buttons readable; scales a bit with window size.
        """
        w = max(1, self.width())
        h = max(1, self.height())

        # Button scale (based on window)
        # Aim: nice “big” buttons like in your mock
        btn_w = max(260, min(420, int(w * 0.34)))
        btn_h = max(78, min(130, int(h * 0.12)))

        self.btn_medical.set_scale(btn_w, btn_h)
        self.btn_law.set_scale(btn_w, btn_h)
        self.btn_technical.set_scale(btn_w, btn_h)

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
