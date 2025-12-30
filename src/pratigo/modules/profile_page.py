"""Profile page with stats and avatar selection."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QProgressBar,
    QSizePolicy,
)

from pratigo.core import paths
from pratigo.core.constants import MAX_LEVELS
from pratigo.core.module_registry import iter_module_specs
from pratigo.ui.image_button import ImageButton
from pratigo.ui.top_bar import TopBar

MODULE_SPECS = list(iter_module_specs())


class ProfilePage(QWidget):
    """User profile page with progress stats and avatar selection."""
    MODULES = MODULE_SPECS

    def __init__(
        self,
        db,
        on_back,
        audio=None,
        open_settings_callback=None,
        get_avatar_path=None,
        set_avatar_path=None,
        set_avatar_id=None,
        go_home_callback=None,
        parent=None,
    ):
        """Initialize the profile page with database and callbacks."""
        super().__init__(parent)

        self.db = db
        self.on_back = on_back
        self.audio = audio

        self.open_settings_callback = open_settings_callback
        self.get_avatar_path = get_avatar_path
        self.set_avatar_path = set_avatar_path
        self.set_avatar_id = set_avatar_id
        self.go_home_callback = go_home_callback

        self.max_level = MAX_LEVELS

        self._assets_root = paths.assets_dir()
        self._profile_assets = self._assets_root / "profile_page"
        self._avatars_dir = self._assets_root / "avatars"

        self._chooser_visible = False
        self._selected_avatar_index = None

        self.setObjectName("ProfilePage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        # keep local styling for profile cards (we can move to theme later)
        self.setStyleSheet("""
            QWidget#ProfilePage { background: #F7E8AA; }

            QWidget#ProfileCard {
                background: rgba(255,255,255,180);
                border-radius: 26px;
            }

            QProgressBar {
                border: none;
                background: rgba(0,0,0,18);
                border-radius: 8px;
                height: 16px;
            }
            QProgressBar::chunk {
                border-radius: 8px;
                background: rgba(0,0,0,160);
            }
        """)

        self._build_ui()
        self.refresh_stats()
        self.refresh_avatar()

    def _build_ui(self):
        """Build the profile page layout."""
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 18)
        root.setSpacing(14)

        # Shared TopBar
        self.topbar = TopBar(
            title="Pratigo",
            on_back=self._back,
            on_open_profile=None,  # already on profile
            on_open_settings=self._open_settings,
            on_logo_clicked=self._go_home,
            get_avatar_path=self.get_avatar_path,
            get_logo_path=None,
        )
        root.addWidget(self.topbar)

        # Body row
        body_row = QHBoxLayout()
        body_row.setSpacing(22)
        root.addLayout(body_row, 1)

        # LEFT CARD
        self.left_panel = QWidget()
        self.left_panel.setObjectName("ProfileCard")
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(26, 18, 26, 18)
        left_layout.setSpacing(14)

        change_avatar_img = self._profile_assets / "change_avatar_image.png"
        self.lbl_change_avatar = QLabel()
        self.lbl_change_avatar.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._pm_change_avatar = self._pix(change_avatar_img)
        self.lbl_change_avatar.setPixmap(self._pm_change_avatar)
        left_layout.addWidget(self.lbl_change_avatar, 0, Qt.AlignmentFlag.AlignHCenter)

        # Container: either avatar_preview OR chooser_grid (never both)
        self.avatar_switch_container = QWidget()
        switch_v = QVBoxLayout(self.avatar_switch_container)
        switch_v.setContentsMargins(0, 0, 0, 0)
        switch_v.setSpacing(0)
        switch_v.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        left_layout.addWidget(self.avatar_switch_container, 0, Qt.AlignmentFlag.AlignHCenter)

        # Big avatar preview
        self.avatar_preview = QLabel()
        self.avatar_preview.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.avatar_preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.avatar_preview.mousePressEvent = self._on_avatar_preview_clicked  # type: ignore
        switch_v.addWidget(self.avatar_preview, 0, Qt.AlignmentFlag.AlignHCenter)

        # Chooser (2x3)
        self.chooser_container = QWidget()
        chooser_layout = QGridLayout(self.chooser_container)
        chooser_layout.setContentsMargins(0, 0, 0, 0)
        chooser_layout.setHorizontalSpacing(12)
        chooser_layout.setVerticalSpacing(12)
        chooser_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        self.avatar_choice_buttons = []
        idx = 1
        for r in range(2):
            for c in range(3):
                btn = ImageButton(self._find_avatar_file(idx) or "")
                btn.clicked.connect(lambda _, x=idx: self._select_avatar_index(x))
                self.avatar_choice_buttons.append(btn)
                chooser_layout.addWidget(btn, r, c, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
                idx += 1

        self.chooser_container.setVisible(False)
        switch_v.addWidget(self.chooser_container, 0, Qt.AlignmentFlag.AlignHCenter)

        left_layout.addStretch(1)
        body_row.addWidget(self.left_panel, 1)

        # STICK
        stick_path = self._profile_assets / "long_stick.png"
        self.lbl_long_stick = QLabel()
        self.lbl_long_stick.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter)
        self._pm_long_stick = self._pix(stick_path)
        self.lbl_long_stick.setPixmap(self._pm_long_stick)
        body_row.addWidget(self.lbl_long_stick, 0)

        # RIGHT CARD
        self.right_panel = QWidget()
        self.right_panel.setObjectName("ProfileCard")
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(26, 18, 26, 18)
        right_layout.setSpacing(14)

        stats_img = self._profile_assets / "stats_image.png"
        self.lbl_stats = QLabel()
        self.lbl_stats.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._pm_stats = self._pix(stats_img)
        self.lbl_stats.setPixmap(self._pm_stats)
        right_layout.addWidget(self.lbl_stats, 0, Qt.AlignmentFlag.AlignHCenter)

        overall_img = self._profile_assets / "overal_progress_text.png"
        self.lbl_overall_text = QLabel()
        self.lbl_overall_text.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._pm_overall_text = self._pix(overall_img)
        self.lbl_overall_text.setPixmap(self._pm_overall_text)
        right_layout.addWidget(self.lbl_overall_text, 0, Qt.AlignmentFlag.AlignHCenter)

        prog_row = QHBoxLayout()
        prog_row.setSpacing(10)

        self.overall_bar = QProgressBar()
        self.overall_bar.setRange(0, 100)
        self.overall_bar.setTextVisible(False)
        self.overall_bar.setFixedHeight(18)

        self.lbl_overall_pct = QLabel("0%")
        self.lbl_overall_pct.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_overall_pct.setStyleSheet("font-size: 18px; font-weight: 900; color: rgba(0,0,0,200);")

        prog_row.addWidget(self.overall_bar, 1)
        prog_row.addWidget(self.lbl_overall_pct, 0)
        right_layout.addLayout(prog_row)

        right_layout.addStretch(1)
        body_row.addWidget(self.right_panel, 2)

        # Bottom cards
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(18)
        root.addLayout(bottom_row)

        self.module_widgets = {}

        def make_module_block(header_img_name: str):
            w = QWidget()
            w.setObjectName("ProfileCard")
            l = QVBoxLayout(w)
            l.setContentsMargins(22, 18, 22, 18)
            l.setSpacing(10)

            header_img = self._profile_assets / header_img_name
            lbl_header = QLabel()
            lbl_header.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            pm_header = self._pix(header_img)
            lbl_header.setPixmap(pm_header)

            comp_img = self._profile_assets / "complated_level_text.png"
            lbl_comp = QLabel()
            lbl_comp.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            pm_comp = self._pix(comp_img)
            lbl_comp.setPixmap(pm_comp)

            lbl_value = QLabel("0 / 10")
            lbl_value.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            lbl_value.setStyleSheet("font-size: 22px; font-weight: 900; color: rgba(0,0,0,200);")

            l.addWidget(lbl_header, 0, Qt.AlignmentFlag.AlignHCenter)
            l.addWidget(lbl_comp, 0, Qt.AlignmentFlag.AlignHCenter)
            l.addWidget(lbl_value, 0, Qt.AlignmentFlag.AlignHCenter)

            return w, lbl_header, lbl_value, pm_header

        spec_med, spec_law, spec_tech = self.MODULES
        w_med, lbl_med_header, lbl_med_value, pm_med_header = make_module_block(spec_med.profile_header_image)
        w_law, lbl_law_header, lbl_law_value, pm_law_header = make_module_block(spec_law.profile_header_image)
        w_tech, lbl_tech_header, lbl_tech_value, pm_tech_header = make_module_block(spec_tech.profile_header_image)

        self.module_widgets[spec_med.key] = {"widget": w_med, "header": lbl_med_header, "value": lbl_med_value, "pm_header": pm_med_header}
        self.module_widgets[spec_law.key] = {"widget": w_law, "header": lbl_law_header, "value": lbl_law_value, "pm_header": pm_law_header}
        self.module_widgets[spec_tech.key] = {"widget": w_tech, "header": lbl_tech_header, "value": lbl_tech_value, "pm_header": pm_tech_header}

        short_stick_path = self._profile_assets / "short_stick.png"
        self._pm_short_stick = self._pix(short_stick_path)

        def short_stick_label():
            lbl = QLabel()
            lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter)
            lbl.setPixmap(self._pm_short_stick)
            return lbl

        bottom_row.addWidget(w_med, 1)
        self.lbl_short_1 = short_stick_label()
        bottom_row.addWidget(self.lbl_short_1, 0)
        bottom_row.addWidget(w_law, 1)
        self.lbl_short_2 = short_stick_label()
        bottom_row.addWidget(self.lbl_short_2, 0)
        bottom_row.addWidget(w_tech, 2)

        self._apply_scaling()

    def _open_settings(self):
        """Open the settings page via callback."""
        if self.audio:
            try:
                self.audio.play_click()
            except Exception:
                pass
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    def _go_home(self):
        """Return to the home page via callback."""
        if self.audio:
            try:
                self.audio.play_click()
            except Exception:
                pass
        if callable(self.go_home_callback):
            self.go_home_callback()

    def _pix(self, path: Path) -> QPixmap:
        """Load a pixmap from a path or return an empty pixmap."""
        return QPixmap(str(path)) if path.exists() else QPixmap()

    # -------------------------
    # Scaling
    # -------------------------
    def resizeEvent(self, event):
        """Scale assets when the widget is resized."""
        super().resizeEvent(event)
        self._apply_scaling()

    def _apply_scaling(self):
        """Apply responsive scaling to profile page assets."""
        w = max(1, self.width())
        h = max(1, self.height())

        # Title/images scale (unchanged logic)
        if not getattr(self, "_pm_change_avatar", QPixmap()).isNull():
            cw = max(250, min(520, int(w * 0.35)))
            self.lbl_change_avatar.setPixmap(self._pm_change_avatar.scaled(
                QSize(cw, 120),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))

        if not getattr(self, "_pm_stats", QPixmap()).isNull():
            sw = max(220, min(480, int(w * 0.33)))
            self.lbl_stats.setPixmap(self._pm_stats.scaled(
                QSize(sw, 120),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))

        if not getattr(self, "_pm_overall_text", QPixmap()).isNull():
            ow = max(260, min(520, int(w * 0.36)))
            self.lbl_overall_text.setPixmap(self._pm_overall_text.scaled(
                QSize(ow, 120),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))

        # Long stick
        if not getattr(self, "_pm_long_stick", QPixmap()).isNull():
            stick_h = max(280, min(520, int(h * 0.52)))
            stick_w = max(12, min(28, int(w * 0.02)))
            self.lbl_long_stick.setPixmap(self._pm_long_stick.scaled(
                QSize(stick_w, stick_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))

        # Avatar preview size
        base_av = int(min(w, h) * 0.28)
        base_av = max(190, min(340, base_av))
        if not self._chooser_visible:
            self._set_avatar_preview_pixmap(base_av)

        # Chooser button size + container exact fit (2x3)
        chooser_btn = int(min(w, h) * 0.10)
        chooser_btn = max(78, min(118, chooser_btn))
        for b in self.avatar_choice_buttons:
            b.set_scale(chooser_btn, chooser_btn)

        chooser_h = (chooser_btn * 2) + 12
        chooser_w = (chooser_btn * 3) + (12 * 2)
        self.chooser_container.setFixedSize(max(chooser_w, 1), max(chooser_h, 1))

        # Bottom headers
        header_h = max(58, min(86, int(h * 0.095)))
        for _key, d in self.module_widgets.items():
            pmh = d.get("pm_header")
            mw = d["widget"].width()
            avail_w = max(140, mw - 44)
            if isinstance(pmh, QPixmap) and not pmh.isNull():
                d["header"].setPixmap(pmh.scaled(
                    QSize(avail_w, header_h),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                ))

        # Short sticks
        if not self._pm_short_stick.isNull():
            sh = max(90, min(170, int(h * 0.16)))
            sw = max(10, min(26, int(w * 0.02)))
            self.lbl_short_1.setPixmap(self._pm_short_stick.scaled(
                QSize(sw, sh),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
            self.lbl_short_2.setPixmap(self._pm_short_stick.scaled(
                QSize(sw, sh),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))

    # -------------------------
    # Avatar logic (unchanged)
    # -------------------------
    def _find_avatar_file(self, idx: int) -> str | None:
        """Return the avatar file path for a numeric index if it exists."""
        for ext in ("jpeg", "jpg", "png", "webp"):
            p = self._avatars_dir / f"avatar_{idx}.{ext}"
            if p.exists():
                return str(p)
        return None

    def _current_avatar_path(self) -> str | None:
        """Return the current avatar path from the callback."""
        if callable(self.get_avatar_path):
            try:
                p = self.get_avatar_path()
                return str(p) if p else None
            except Exception:
                return None
        return None

    def _set_avatar_preview_pixmap(self, target_size: int):
        """Render and crop the avatar preview to a square."""
        path = self._current_avatar_path() or self._find_avatar_file(1)
        if not path:
            self.avatar_preview.setText("")
            return

        pm = QPixmap(str(path))
        if pm.isNull():
            self.avatar_preview.setText("")
            return

        scaled = pm.scaled(
            QSize(target_size, target_size),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation
        )
        x = max(0, (scaled.width() - target_size) // 2)
        y = max(0, (scaled.height() - target_size) // 2)
        cropped = scaled.copy(x, y, target_size, target_size)

        self.avatar_preview.setPixmap(cropped)
        self.avatar_preview.setFixedSize(target_size, target_size)

    def _on_avatar_preview_clicked(self, event):
        """Switch from preview mode to the avatar chooser grid."""
        if self.audio:
            try:
                self.audio.play_click()
            except Exception:
                pass

        self._chooser_visible = True
        self.avatar_preview.setVisible(False)
        self.chooser_container.setVisible(True)
        self._apply_scaling()

    def _select_avatar_index(self, idx: int):
        """Handle avatar selection from the chooser grid."""
        if self.audio:
            try:
                self.audio.play_click()
            except Exception:
                pass

        avatar_path = self._find_avatar_file(idx)

        if avatar_path and callable(self.set_avatar_path):
            try:
                self.set_avatar_path(str(avatar_path))
            except Exception:
                pass
        else:
            if callable(self.set_avatar_id):
                try:
                    self.set_avatar_id(idx)
                except Exception:
                    pass

        self._chooser_visible = False
        self.chooser_container.setVisible(False)
        self.avatar_preview.setVisible(True)

        self.refresh_avatar()
        if hasattr(self, "topbar") and self.topbar:
            self.topbar.refresh_avatar()

    def refresh_avatar(self):
        """Refresh avatar visibility and scaling based on chooser state."""
        self.avatar_preview.setVisible(not self._chooser_visible)
        self.chooser_container.setVisible(self._chooser_visible)
        self._apply_scaling()

    # -------------------------
    # Stats (DB)
    # -------------------------
    def showEvent(self, event):
        """Refresh stats and avatar when the page becomes visible."""
        super().showEvent(event)
        self.refresh_stats()
        self.refresh_avatar()
        if hasattr(self, "topbar") and self.topbar:
            self.topbar.refresh_avatar()

    def refresh_stats(self):
        """Refresh all progress stats from the database."""
        try:
            overall = self._get_overall_stats()
            total_possible = self.max_level * len(self.MODULES)
            completion_pct = int(round((overall["completed"] / total_possible) * 100)) if total_possible > 0 else 0

            self.overall_bar.setValue(completion_pct)
            self.lbl_overall_pct.setText(f"{completion_pct}%")

            for spec in self.MODULES:
                s = self._get_module_stats(spec.key)
                lbl = self.module_widgets.get(spec.key, {}).get("value")
                if lbl:
                    lbl.setText(f"{s['completed']} / {self.max_level}")

        except Exception:
            self.overall_bar.setValue(0)
            self.lbl_overall_pct.setText("0%")
            for spec in self.MODULES:
                lbl = self.module_widgets.get(spec.key, {}).get("value")
                if lbl:
                    lbl.setText(f"0 / {self.max_level}")

    def _get_module_stats(self, module: str) -> dict:
        """Return completed and unlocked counts for a module."""
        conn = self.db.connect()
        cur = conn.cursor()

        completed_count = cur.execute(
            "SELECT COUNT(*) FROM user_progress WHERE module = ? AND is_completed = 1;",
            (module,),
        ).fetchone()[0]

        unlocked_count = cur.execute(
            "SELECT COUNT(*) FROM user_progress WHERE module = ? AND is_unlocked = 1;",
            (module,),
        ).fetchone()[0]

        return {"completed": int(completed_count), "unlocked": int(unlocked_count)}

    def _get_overall_stats(self) -> dict:
        """Return aggregated stats across all modules."""
        totals = {"completed": 0, "unlocked": 0}
        for spec in self.MODULES:
            s = self._get_module_stats(spec.key)
            totals["completed"] += s["completed"]
            totals["unlocked"] += s["unlocked"]
        return totals

    # -------------------------
    # Navigation
    # -------------------------
    def _back(self):
        """Navigate back using the provided callback."""
        if self.audio:
            try:
                self.audio.play_click()
            except Exception:
                pass
        self.on_back()
