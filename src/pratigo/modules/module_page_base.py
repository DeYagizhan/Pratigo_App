"""Shared base widgets for module pages and backgrounds."""

from __future__ import annotations

import html
from pathlib import Path

from PyQt6.QtCore import Qt, QRect, QRectF, QSize
from PyQt6.QtGui import (
    QPixmap,
    QPainter,
    QIcon,
    QFont,
    QColor,
    QPen,
    QPainterPath,
    QTextDocument,
    QFontMetrics,
)
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QSizePolicy,
)

from pratigo.core import paths
from pratigo.core.constants import MAX_LEVELS
from pratigo.core.module_registry import ModuleSpec
from pratigo.modules.questions_page import QuestionsPage
from pratigo.ui.top_bar import TopBar
from pratigo.ui.image_button import ImageButton
from pratigo.ui import theme


def _clamp(value: int, min_value: int, max_value: int) -> int:
    """Clamp an integer between min_value and max_value."""
    return max(min_value, min(max_value, int(value)))


class StitchedCard(QWidget):
    """Yellow card surface with stitched border decoration."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._radius = 34
        self._stitch_inset = 12
        self._stitch_thickness = 4
        self._stitch_len = 28
        self._stitch_gap = 16
        self._bg_color = QColor("#D9D46A")  # slightly warmer yellow like reference
        self._stitch_color = QColor("#FFFFFF")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def set_style(
        self,
        radius: int,
        inset: int,
        thickness: int,
        segment_len: int,
        gap: int,
    ) -> None:
        """Update stitched border sizing and redraw."""
        self._radius = max(1, int(radius))
        self._stitch_inset = max(1, int(inset))
        self._stitch_thickness = max(1, int(thickness))
        self._stitch_len = max(4, int(segment_len))
        self._stitch_gap = max(2, int(gap))
        self.update()

    def _draw_segments(self, painter: QPainter, start: float, end: float, fixed: float, horizontal: bool) -> None:
        pos = start
        while pos + self._stitch_len <= end:
            if horizontal:
                painter.drawLine(int(pos), int(fixed), int(pos + self._stitch_len), int(fixed))
            else:
                painter.drawLine(int(fixed), int(pos), int(fixed), int(pos + self._stitch_len))
            pos += self._stitch_len + self._stitch_gap

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = self.rect().adjusted(0, 0, -1, -1)
        if rect.width() <= 0 or rect.height() <= 0:
            return

        path = QPainterPath()
        path.addRoundedRect(QRectF(rect), self._radius, self._radius)
        painter.fillPath(path, self._bg_color)

        pen = QPen(self._stitch_color)
        pen.setWidth(self._stitch_thickness)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)

        pad = max(self._stitch_inset, self._stitch_thickness)
        max_arc = int(min(rect.width(), rect.height()) * 0.18)
        arc_r = max(8, min(int(self._radius * 0.65), max_arc))

        # top & bottom segments
        x_start = rect.left() + pad + arc_r
        x_end = rect.right() - pad - arc_r
        y_top = rect.top() + pad
        y_bottom = rect.bottom() - pad
        if x_end > x_start:
            self._draw_segments(painter, x_start, x_end, y_top, True)
            self._draw_segments(painter, x_start, x_end, y_bottom, True)

        # left & right segments
        y_start = rect.top() + pad + arc_r
        y_end = rect.bottom() - pad - arc_r
        x_left = rect.left() + pad
        x_right = rect.right() - pad
        if y_end > y_start:
            self._draw_segments(painter, y_start, y_end, x_left, False)
            self._draw_segments(painter, y_start, y_end, x_right, False)

        # corner arcs
        arc_d = arc_r * 2
        tl = QRect(pad, pad, arc_d, arc_d)
        tr = QRect(rect.right() - pad - arc_d, pad, arc_d, arc_d)
        br = QRect(rect.right() - pad - arc_d, rect.bottom() - pad - arc_d, arc_d, arc_d)
        bl = QRect(pad, rect.bottom() - pad - arc_d, arc_d, arc_d)
        painter.drawArc(tl, 90 * 16, 90 * 16)
        painter.drawArc(tr, 0 * 16, 90 * 16)
        painter.drawArc(br, 270 * 16, 90 * 16)
        painter.drawArc(bl, 180 * 16, 90 * 16)


class BackgroundPage(QWidget):
    """
    Background image 'cover' (no squeezing) for module MAIN menu page only.
    """

    def __init__(self, parent=None):
        """Initialize the background widget with no image."""
        super().__init__(parent)
        self._bg_path: Path | None = None
        self._bg_pixmap: QPixmap | None = None
        self._bg_enabled: bool = False
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def set_background_path(self, image_path: Path | None):
        """Set a new background image and trigger repaint."""
        self._bg_path = image_path
        self._bg_pixmap = None
        self._bg_enabled = False

        if image_path and image_path.exists():
            pm = QPixmap(str(image_path))
            if not pm.isNull():
                self._bg_pixmap = pm
                self._bg_enabled = True

        self.update()

    def paintEvent(self, event):
        """Paint a cover-style background image when available."""
        super().paintEvent(event)
        if not self._bg_enabled or not self._bg_pixmap:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        w = self.width()
        h = self.height()
        pm = self._bg_pixmap
        if pm.width() <= 0 or pm.height() <= 0 or w <= 0 or h <= 0:
            return

        scale = max(w / pm.width(), h / pm.height())
        sw = int(pm.width() * scale)
        sh = int(pm.height() * scale)

        scaled = pm.scaled(
            sw,
            sh,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        x = int((sw - w) / 2)
        y = int((sh - h) / 2)

        source = QRect(x, y, w, h)
        target = QRect(0, 0, w, h)
        painter.drawPixmap(target, scaled, source)
        painter.end()


class BaseModulePage(QWidget):
    """
    Pattern-Based reusable module skeleton.
    - Uses BackgroundPage for MAIN module menu background image (cover).
    - Uses TopBar everywhere.
    - Module background colors should come from theme.py via objectName selectors.
    """

    def __init__(
        self,
        db,
        module_spec: ModuleSpec,
        go_back_callback,
        audio=None,
        open_settings_callback=None,
        open_profile_callback=None,
        get_avatar_path=None,
        go_home_callback=None,
        parent=None,
    ):
        """Build a module page stack for learn and questions flows."""
        super().__init__(parent)

        self.db = db
        self.module_spec = module_spec
        self.module_key = module_spec.key
        self.module_display_name = module_spec.display_name
        self.subtitle_text = module_spec.subtitle
        self.go_back_callback = go_back_callback
        self.audio = audio

        self.open_settings_callback = open_settings_callback
        self.open_profile_callback = open_profile_callback
        self.get_avatar_path = get_avatar_path
        self.go_home_callback = go_home_callback or go_back_callback

        # theme.py uses these IDs:
        # QWidget#ModuleRoot_<module_key>, QWidget#QuestionsRoot_<module_key>
        self.setObjectName(f"ModuleRoot_{self.module_key}")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.current_level = None
        self.level_entries: list[dict] = []
        self.level_index = 0

        # main menu scaling targets
        self._mm_mascot_pm: QPixmap | None = None
        self._mm_mascot_label: QLabel | None = None
        self._mm_btn_learn: ImageButton | None = None
        self._mm_btn_questions: ImageButton | None = None
        self._mm_btn_back_main: ImageButton | None = None

        # learn level screen UI refs
        self.learn_level_tiles: dict[int, QWidget] = {}
        self._learn_level_img_by_level: dict[int, Path | None] = {}
        self._learn_tile_size: tuple[int, int] = (140, 95)
        self._lvl_available_grid: QGridLayout | None = None
        self._lvl_right_mascot_label: QLabel | None = None
        self._lvl_right_mascot_pm: QPixmap | None = None
        self._lvl_learn_text_label: QLabel | None = None
        self._lvl_learn_text_pm: QPixmap | None = None
        self._lvl_grid_wrap: QWidget | None = None

        # learn cards UI refs
        self._cards_header_title: QLabel | None = None
        self._cards_header_subtitle: QLabel | None = None
        self._cards_header_wrap: QWidget | None = None
        self._cards_outer: QWidget | None = None
        self._cards_outer_layout: QVBoxLayout | None = None
        self._cards_card: QWidget | None = None
        self._cards_term: QLabel | None = None
        self._cards_def: QLabel | None = None
        self._cards_ex: QLabel | None = None
        self._cards_syn: QLabel | None = None
        self._btn_prev_img: ImageButton | None = None
        self._btn_next_img: ImageButton | None = None
        self._learn_page_layout: QVBoxLayout | None = None
        self._learn_content_wrap: QWidget | None = None
        self._learn_content_layout: QVBoxLayout | None = None
        self._cards_layout: QVBoxLayout | None = None
        self._cards_header_px: int | None = None
        self._cards_body_px: int | None = None

        # keep references to all TopBars created in this module
        self._topbars: list[TopBar] = []

        main_layout = QVBoxLayout(self)
        self.stack = QStackedLayout()
        main_layout.addLayout(self.stack)

        self.main_menu_page = self._build_main_menu_page()
        self.learn_levels_page = self._build_learn_levels_page()
        self.level_learn_page = self._build_level_learn_page()

        # Questions page (standardized signature)
        self.questions_page = QuestionsPage(
            db=self.db,
            module=self.module_key,
            on_back=lambda: self.stack.setCurrentWidget(self.main_menu_page),
            on_progress_changed=self.on_progress_changed,
            audio=self.audio,
            open_settings_callback=self._open_settings,
            open_profile_callback=self._open_profile,
            get_avatar_path=self._get_avatar_path,
            go_home_callback=self._go_home,
        )

        # Give questions page module theme id selector if it supports it
        try:
            self.questions_page.setObjectName(f"QuestionsRoot_{self.module_key}")
            self.questions_page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        except Exception:
            pass

        self.stack.addWidget(self.main_menu_page)
        self.stack.addWidget(self.learn_levels_page)
        self.stack.addWidget(self.level_learn_page)
        self.stack.addWidget(self.questions_page)

        self.stack.setCurrentWidget(self.main_menu_page)

    # -----------------------
    # Shadow helpers
    # -----------------------
    def _apply_soft_shadow(self, widget: QWidget, blur: int = 28, y: int = 10, alpha: int = 60):
        """Apply a drop shadow effect if the widget has none."""
        try:
            if widget is None:
                return
            if widget.graphicsEffect() is not None:
                return

            eff = QGraphicsDropShadowEffect(widget)
            eff.setBlurRadius(int(blur))
            eff.setOffset(0, int(y))
            from PyQt6.QtGui import QColor
            eff.setColor(QColor(0, 0, 0, int(alpha)))
            widget.setGraphicsEffect(eff)
        except Exception:
            pass

    # -----------------------
    # helpers
    # -----------------------
    def _click(self):
        """Play the standard click sound."""
        if self.audio:
            self.audio.play_click()

    def _get_avatar_path(self):
        """Proxy for the avatar path callback."""
        if callable(self.get_avatar_path):
            return self.get_avatar_path()
        return None

    def _go_home(self):
        """Handle a home navigation action from the TopBar."""
        self._click()
        if callable(self.go_home_callback):
            self.go_home_callback()

    def _open_settings(self):
        """Open the settings view via callback."""
        self._click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    def _open_profile(self):
        """Open the profile view via callback."""
        self._click()
        if callable(self.open_profile_callback):
            self.open_profile_callback()

    def refresh_topbars(self):
        """Force refresh all avatars in topbars."""
        for tb in self._topbars:
            try:
                tb.refresh_avatar()
            except Exception:
                pass

    def _make_topbar(self, title: str, on_back=None) -> TopBar:
        """Create a TopBar and keep a reference for avatar refresh."""
        tb = TopBar(
            title=title,
            on_back=on_back,
            on_open_profile=self._open_profile,
            on_open_settings=self._open_settings,
            get_avatar_path=self._get_avatar_path,
            on_logo_clicked=self._go_home,
            get_logo_path=self._get_logo_path,
        )
        # Store reference for refresh
        self._topbars.append(tb)
        return tb

    # -----------------------
    # assets helpers
    # -----------------------
    def _assets_dir(self) -> Path:
        """Return the shared assets directory."""
        return paths.assets_dir()

    def _get_logo_path(self):
        """Return the first available logo asset path."""
        topbar_dir = self._assets_dir() / "topbar"
        candidates = [
            topbar_dir / "topbar_app_logo.png",
            topbar_dir / "pratigo_logo.png",
            topbar_dir / "topbar_logo.png",
            topbar_dir / "logo.png",
        ]
        for p in candidates:
            if p.exists():
                return p
        return None

    def _find_background_for_module(self) -> Path | None:
        """Resolve the module background image path."""
        bg_dir = self._assets_dir() / "backgrounds"
        if not bg_dir.exists():
            return None

        p = bg_dir / self.module_spec.background_image
        return p if p.exists() else None

    def _buttons_dir(self) -> Path:
        """Return the directory containing main menu button assets."""
        return self._assets_dir() / "page_main_base_buttons"

    def _mascot_skin_path(self) -> Path | None:
        """Resolve the module-specific mascot skin path."""
        skins = self._assets_dir() / "mascot_skins"
        if not skins.exists():
            return None

        p = skins / self.module_spec.mascot_skin
        return p if p.exists() else None

    def _levels_assets_dir(self) -> Path:
        """Return the directory for level screen assets."""
        return self._assets_dir() / "levels_screen"

    def _levels_learn_text_path(self) -> Path | None:
        """Resolve the learn text image for the module."""
        base = self._levels_assets_dir()
        p = base / self.module_spec.learn_text_image
        return p if p.exists() else None

    def _levels_screen_mascot_path(self) -> Path | None:
        """Resolve the mascot image for the levels screen."""
        p = self._assets_dir() / "mascot_skins" / "levels_screen_skin.png"
        return p if p.exists() else None

    def _learn_cards_dir(self) -> Path:
        """Return the directory for learn-card assets."""
        return self._assets_dir() / "learn_cards"

    def _learn_cards_prev_path(self) -> Path:
        """Return the previous-button image path for learn cards."""
        return self._learn_cards_dir() / "previous_button.png"

    def _learn_cards_next_path(self) -> Path:
        """Return the next-button image path for learn cards."""
        return self._learn_cards_dir() / "next_button.png"

    def _resolve_level_image_path(self, lvl: int, is_unlocked: bool) -> Path | None:
        """Resolve a level tile image path, with case-insensitive fallback."""
        base = self._levels_assets_dir()
        folder = "available" if is_unlocked else "locked"
        suffix = "available" if is_unlocked else "locked"
        expected = f"level_{lvl}_{suffix}.png"

        direct = base / folder / expected
        if direct.exists():
            return direct

        # Case-insensitive fallback
        target_dir = base / folder
        if target_dir.exists():
            wanted = expected.lower()
            for p in target_dir.iterdir():
                if p.is_file() and p.name.lower() == wanted:
                    return p

        return None

    # -----------------------
    # transparency helper
    # -----------------------
    def _make_transparent_widget(self, w: QWidget):
        """Force a widget background to be transparent."""
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet((w.styleSheet() or "") + "\nbackground: transparent;\n")

    # =========================================================
    # PAGE 0: MAIN MENU
    # =========================================================
    def _build_main_menu_page(self) -> QWidget:
        """Build the module main menu page."""
        page = BackgroundPage()
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        page.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(page)
        outer.setContentsMargins(18, 14, 18, 18)
        outer.setSpacing(14)

        tb = self._make_topbar(title="", on_back=None)
        try:
            tb.set_back_visible(False)
        except Exception:
            pass
        outer.addWidget(tb)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(28)
        outer.addLayout(body, 1)

        self._mm_mascot_label = QLabel()
        self._mm_mascot_label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self._mm_mascot_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._make_transparent_widget(self._mm_mascot_label)
        body.addWidget(self._mm_mascot_label, 1)

        center_col = QVBoxLayout()
        center_col.setContentsMargins(0, 0, 0, 0)
        center_col.setSpacing(18)
        body.addLayout(center_col, 0)

        center_col.addStretch(1)

        btn_dir = self._buttons_dir()
        learn_png = btn_dir / "learn.png"
        questions_png = btn_dir / "questions.png"
        back_png = btn_dir / "back_to_main.png"

        self._mm_btn_learn = ImageButton(learn_png)
        self._mm_btn_questions = ImageButton(questions_png)
        self._mm_btn_back_main = ImageButton(back_png)

        self._mm_btn_learn.clicked.connect(lambda: (self._click(), self.open_learn_levels()))
        self._mm_btn_questions.clicked.connect(lambda: (self._click(), self.stack.setCurrentWidget(self.questions_page)))
        self._mm_btn_back_main.clicked.connect(lambda: (self._click(), self.go_back_callback()))

        center_col.addWidget(self._mm_btn_learn, 0, Qt.AlignmentFlag.AlignHCenter)
        center_col.addWidget(self._mm_btn_questions, 0, Qt.AlignmentFlag.AlignHCenter)
        center_col.addWidget(self._mm_btn_back_main, 0, Qt.AlignmentFlag.AlignHCenter)

        center_col.addStretch(1)

        right_spacer = QWidget()
        right_spacer.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._make_transparent_widget(right_spacer)
        body.addWidget(right_spacer, 1)

        bg = self._find_background_for_module()
        if bg is not None:
            page.set_background_path(bg)

        mp = self._mascot_skin_path()
        self._mm_mascot_pm = QPixmap(str(mp)) if mp and mp.exists() else None

        self._apply_main_menu_scaling()
        return page

    def _apply_main_menu_scaling(self):
        """Scale main menu elements based on the current window size."""
        if not (self._mm_btn_learn and self._mm_btn_questions and self._mm_btn_back_main and self._mm_mascot_label):
            return

        w = max(1, self.width())
        h = max(1, self.height())

        btn_w = max(320, min(520, int(w * 0.40)))
        btn_h = max(78, min(140, int(h * 0.12)))

        self._mm_btn_learn.set_scale(btn_w, btn_h)
        self._mm_btn_questions.set_scale(btn_w, btn_h)
        self._mm_btn_back_main.set_scale(max(280, int(btn_w * 0.78)), max(70, int(btn_h * 0.90)))

        mascot_target_h = max(260, min(560, int(h * 0.62)))
        mascot_target_w = max(200, min(560, int(w * 0.30)))

        if self._mm_mascot_pm and not self._mm_mascot_pm.isNull():
            scaled = self._mm_mascot_pm.scaled(
                QSize(mascot_target_w, mascot_target_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._mm_mascot_label.setPixmap(scaled)
        else:
            self._mm_mascot_label.setPixmap(QPixmap())
            self._mm_mascot_label.setText("")

    def resizeEvent(self, event):
        """Propagate resize events to internal scaling handlers."""
        super().resizeEvent(event)
        self._apply_main_menu_scaling()
        self._apply_learn_levels_scaling()
        self._apply_cards_scaling()

    # =========================================================
    # DB PROGRESS / UNLOCK HELPERS (fixed)
    # =========================================================
    def _db_get_unlocked_set(self) -> set[int]:
        """Return unlocked levels as a set, defaulting to {1} on error."""
        try:
            fn = getattr(self.db, "get_unlocked_levels", None)
            if callable(fn):
                levels = fn(self.module_key)
                if levels:
                    return {int(x) for x in levels}
        except Exception:
            pass
        return {1}

    def _is_level_unlocked(self, level: int) -> bool:
        """Return True if the given level is unlocked."""
        if level <= 1:
            return True
        unlocked = self._db_get_unlocked_set()
        return int(level) in unlocked

    def _on_learn_level_clicked(self, level: int):
        """Handle a learn-level click, checking DB unlocks each time."""
        self._click()
        if self._is_level_unlocked(level):
            self.show_level_learn(level)

    # =========================================================
    # PAGE 1: LEARN LEVEL SELECT
    # =========================================================
    def _build_learn_levels_page(self) -> QWidget:
        """Build the level selection page for the learn flow."""
        page = QWidget()
        page.setObjectName(f"ModuleRoot_{self.module_key}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        outer = QVBoxLayout(page)
        outer.setContentsMargins(18, 14, 18, 18)
        outer.setSpacing(10)

        tb = self._make_topbar(title="", on_back=lambda: self.stack.setCurrentWidget(self.main_menu_page))
        try:
            tb.set_back_visible(True)
        except Exception:
            pass
        outer.addWidget(tb)

        self._lvl_learn_text_label = QLabel()
        self._lvl_learn_text_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        self._make_transparent_widget(self._lvl_learn_text_label)

        lt = self._levels_learn_text_path()
        if lt:
            pm = QPixmap(str(lt))
            if not pm.isNull():
                self._lvl_learn_text_pm = pm
                self._lvl_learn_text_label.setPixmap(pm)
        outer.addWidget(self._lvl_learn_text_label)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(22)
        outer.addLayout(body, 1)

        left = QWidget()
        self._make_transparent_widget(left)
        left.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        left_col = QVBoxLayout(left)
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(18)

        grid_wrap = QWidget(left)
        self._lvl_grid_wrap = grid_wrap
        grid_wrap.setStyleSheet("background: transparent; border: none;")
        grid_wrap.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        grid = QGridLayout()
        grid_wrap.setLayout(grid)
        grid.setContentsMargins(10, 10, 10, 10)
        grid.setHorizontalSpacing(20)
        grid.setVerticalSpacing(20)
        grid.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._lvl_available_grid = grid

        positions = {
            1: (0, 0), 2: (0, 1), 3: (0, 2),
            4: (1, 0), 5: (1, 1), 6: (1, 2),
            7: (2, 0), 8: (2, 1), 9: (2, 2), 10: (2, 3),
        }

        self.learn_level_tiles = {}

        for lvl in range(1, MAX_LEVELS + 1):
            is_unlocked = self._is_level_unlocked(lvl)
            img_path = self._resolve_level_image_path(lvl, is_unlocked)

            btn = QPushButton()
            tile_w, tile_h = self._learn_tile_size
            btn.setFixedSize(tile_w, tile_h)
            btn.setStyleSheet("background: transparent; border: none;")

            # Always connect to the same handler (fixes refresh-click issue)
            btn.clicked.connect(lambda _, x=lvl: self._on_learn_level_clicked(x))

            # enable/disable + cursor now comes from current DB state
            btn.setEnabled(bool(is_unlocked))
            btn.setCursor(Qt.CursorShape.PointingHandCursor if is_unlocked else Qt.CursorShape.ForbiddenCursor)

            self._learn_level_img_by_level[lvl] = img_path
            if img_path and img_path.exists():
                btn.setText("")
                btn.setStyleSheet("background: transparent; border: none;")
                self._set_learn_tile_icon(btn, img_path, tile_w, tile_h)
            else:
                btn.setText(f"L-{lvl}")
                btn.setStyleSheet("background: red; color: white; font-weight: bold; border-radius: 10px;")

            if lvl in positions:
                r, c = positions[lvl]
                grid.addWidget(btn, r, c)
                self.learn_level_tiles[lvl] = btn

        left_col.addWidget(grid_wrap, 1)

        right = QWidget()
        self._make_transparent_widget(right)
        right.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        right_col = QVBoxLayout(right)
        self._lvl_right_mascot_label = QLabel()
        self._lvl_right_mascot_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._make_transparent_widget(self._lvl_right_mascot_label)
        self._lvl_right_mascot_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        mp = self._levels_screen_mascot_path()
        if mp:
            self._lvl_right_mascot_pm = QPixmap(str(mp))
            if self._lvl_right_mascot_pm and not self._lvl_right_mascot_pm.isNull():
                self._lvl_right_mascot_label.setPixmap(self._lvl_right_mascot_pm)

        right_col.addWidget(self._lvl_right_mascot_label, 1)

        body.addWidget(left, 3)
        body.addWidget(right, 1)

        return page

    def refresh_learn_level_buttons(self):
        """
        Refresh visuals + enabled/cursor only.
        Click is already correct because all buttons call _on_learn_level_clicked().
        """
        for lvl, btn in self.learn_level_tiles.items():
            if not isinstance(btn, QPushButton):
                continue

            is_unlocked = self._is_level_unlocked(lvl)
            img_path = self._resolve_level_image_path(lvl, is_unlocked)
            self._learn_level_img_by_level[lvl] = img_path

            btn.setEnabled(bool(is_unlocked))
            btn.setCursor(Qt.CursorShape.PointingHandCursor if is_unlocked else Qt.CursorShape.ForbiddenCursor)

            if img_path and img_path.exists():
                btn.setText("")
                btn.setStyleSheet("background: transparent; border: none;")
                tile_w, tile_h = self._learn_tile_size
                self._set_learn_tile_icon(btn, img_path, tile_w, tile_h)
            else:
                btn.setText(f"L-{lvl}")
                btn.setStyleSheet("background: red; color: white; font-weight: bold; border-radius: 10px;")

    def _set_learn_tile_icon(self, btn: QPushButton, img_path: Path | None, tile_w: int, tile_h: int) -> None:
        """Apply the learn-level tile image to a button with scaling."""
        btn.setFixedSize(int(tile_w), int(tile_h))
        btn.setIconSize(QSize(int(tile_w), int(tile_h)))

        if not img_path or not img_path.exists():
            btn.setIcon(QIcon())
            return

        pm = QPixmap(str(img_path))
        if pm.isNull():
            btn.setIcon(QIcon())
            return

        scale = 0.88
        target_w = int(tile_w * scale)
        target_h = int(tile_h * scale)

        pm2 = pm.scaled(
            target_w,
            target_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        canvas = QPixmap(int(tile_w), int(tile_h))
        canvas.fill(Qt.GlobalColor.transparent)

        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        x = (canvas.width() - pm2.width()) // 2
        y = (canvas.height() - pm2.height()) // 2
        painter.drawPixmap(x, y, pm2)
        painter.end()

        btn.setIcon(QIcon(canvas))
        btn.setIconSize(canvas.size())

    def _apply_learn_levels_scaling(self):
        """Scale learn-level tiles and header assets on resize."""
        w = max(1, self.width())
        h = max(1, self.height())

        base = min(w, h)
        btn_w = _clamp(int(base * 0.20), 100, 280)
        btn_h = _clamp(int(btn_w * 0.70), 70, 180)
        gap = _clamp(int(btn_w * 0.12), 10, 24)
        self._learn_tile_size = (btn_w, btn_h)

        for lvl, tile in self.learn_level_tiles.items():
            if isinstance(tile, QPushButton):
                img_path = self._learn_level_img_by_level.get(lvl)
                if img_path and img_path.exists():
                    self._set_learn_tile_icon(tile, img_path, btn_w, btn_h)
                else:
                    tile.setFixedSize(btn_w, btn_h)
                    tile.setIconSize(QSize(btn_w, btn_h))

        if self._lvl_available_grid:
            self._lvl_available_grid.setHorizontalSpacing(gap)
            self._lvl_available_grid.setVerticalSpacing(gap)

        if self._lvl_learn_text_label and self._lvl_learn_text_pm and not self._lvl_learn_text_pm.isNull():
            target_w = _clamp(int(w * 0.70), 360, 980)
            target_h = _clamp(int(h * 0.18), 80, 180)
            pm = self._lvl_learn_text_pm.scaled(
                QSize(target_w, target_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._lvl_learn_text_label.setPixmap(pm)

        if self._lvl_right_mascot_label and self._lvl_right_mascot_pm and not self._lvl_right_mascot_pm.isNull():
            target_w = _clamp(int(w * 0.30), 240, 520)
            target_h = _clamp(int(h * 0.70), 320, 680)
            pm = self._lvl_right_mascot_pm.scaled(
                QSize(target_w, target_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._lvl_right_mascot_label.setPixmap(pm)

    def open_learn_levels(self):
        """Show the learn-level selection page with refreshed state."""
        self.refresh_learn_level_buttons()
        self._apply_learn_levels_scaling()
        self.stack.setCurrentWidget(self.learn_levels_page)

    # =========================================================
    # PAGE 2: LEARN TERMS (LEARN CARDS)
    # =========================================================
    def _build_level_learn_page(self) -> QWidget:
        """Build the learn-cards page for a single level."""
        page = QWidget()
        page.setObjectName(f"ModuleRoot_{self.module_key}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._learn_page_layout = QVBoxLayout(page)
        self._learn_page_layout.setContentsMargins(18, 14, 18, 18)
        self._learn_page_layout.setSpacing(14)

        tb = self._make_topbar("", on_back=lambda: self.stack.setCurrentWidget(self.learn_levels_page))
        try:
            tb.set_back_visible(True)
        except Exception:
            pass
        self._learn_page_layout.addWidget(tb)

        self._learn_content_wrap = QWidget()
        self._make_transparent_widget(self._learn_content_wrap)
        self._learn_content_layout = QVBoxLayout(self._learn_content_wrap)
        self._learn_content_layout.setContentsMargins(0, 0, 0, 0)
        self._learn_content_layout.setSpacing(14)
        self._learn_page_layout.addWidget(self._learn_content_wrap, 1)

        # --- HEADER (NO background container) ---
        header = QWidget()
        self._make_transparent_widget(header)
        header.setStyleSheet("background: transparent; border: none;")
        self._cards_header_wrap = header

        header_lay = QVBoxLayout(header)
        # tighter like reference; also helps subtitle stay ~1-2 lines, not 3
        header_lay.setContentsMargins(0, 4, 0, 2)
        header_lay.setSpacing(2)

        self._cards_header_title = QLabel("Medical - Level 1 Terms")
        self._cards_header_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        title_font = QFont()
        title_font.setFamilies(["Fredoka", "Baloo 2", "Nunito", "Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        title_font.setPointSize(30)  # will be overridden by resize scaling (pixel)
        title_font.setBold(True)
        title_font.setWeight(QFont.Weight.Black)
        self._cards_header_title.setFont(title_font)
        self._cards_header_title.setStyleSheet("color: #000000;")
        self._cards_header_title.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        # Force exactly two lines (no extra wrapping).
        self._cards_header_subtitle = QLabel("Study these key terms\nbefore starting the questions.")
        self._cards_header_subtitle.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        sub_font = QFont()
        sub_font.setFamilies(["Fredoka", "Baloo 2", "Nunito", "Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        sub_font.setPointSize(18)  # will be overridden by resize scaling (pixel)
        sub_font.setBold(True)
        self._cards_header_subtitle.setFont(sub_font)
        self._cards_header_subtitle.setStyleSheet("color: #000000;")
        self._cards_header_subtitle.setWordWrap(False)
        self._cards_header_subtitle.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        header_lay.addWidget(self._cards_header_title, 0, Qt.AlignmentFlag.AlignHCenter)
        header_lay.addWidget(self._cards_header_subtitle, 0, Qt.AlignmentFlag.AlignHCenter)
        self._learn_content_layout.addWidget(header, 0, Qt.AlignmentFlag.AlignHCenter)

        # --- OUTER TURQUOISE FRAME ---
        self._cards_outer = QWidget()
        self._cards_outer_layout = QVBoxLayout(self._cards_outer)
        self._cards_outer_layout.setContentsMargins(20, 20, 20, 20)  # will be updated by scaling (frame thickness)
        self._cards_outer_layout.setSpacing(0)
        self._apply_soft_shadow(self._cards_outer, blur=36, y=12, alpha=60)

        # --- INNER YELLOW CARD WITH STITCH ---
        self._cards_card = StitchedCard()
        self._cards_outer_layout.addWidget(self._cards_card, 1)
        self._cards_outer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._cards_layout = QVBoxLayout(self._cards_card)
        self._cards_layout.setContentsMargins(48, 36, 48, 36)  # will be updated by scaling
        self._cards_layout.setSpacing(22)
        self._cards_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # TERM (BIG + RED like reference)
        self._cards_term = QLabel("symptom")
        self._cards_term.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._cards_term.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._cards_term.setWordWrap(True)
        term_font = QFont()
        term_font.setFamilies(["Fredoka One", "Fredoka", "Baloo 2", "Nunito", "Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        term_font.setPointSize(36)  # overridden by pixel scaling
        term_font.setBold(True)
        term_font.setWeight(QFont.Weight.Black)
        self._cards_term.setFont(term_font)
        self._cards_term.setStyleSheet("color: #E53935; background: transparent;")
        self._cards_layout.addWidget(self._cards_term)

        # Sections (rich text)
        self._cards_def = QLabel()
        self._cards_def.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._cards_def.setWordWrap(True)
        self._cards_def.setTextFormat(Qt.TextFormat.RichText)
        self._cards_def.setStyleSheet("color: #000000; background: transparent;")
        self._cards_def.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self._cards_layout.addWidget(self._cards_def)

        self._cards_ex = QLabel()
        self._cards_ex.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._cards_ex.setWordWrap(True)
        self._cards_ex.setTextFormat(Qt.TextFormat.RichText)
        self._cards_ex.setStyleSheet("color: #000000; background: transparent;")
        self._cards_ex.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self._cards_layout.addWidget(self._cards_ex)

        self._cards_syn = QLabel()
        self._cards_syn.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._cards_syn.setWordWrap(True)
        self._cards_syn.setTextFormat(Qt.TextFormat.RichText)
        self._cards_syn.setStyleSheet("color: #000000; background: transparent;")
        self._cards_syn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self._cards_layout.addWidget(self._cards_syn)

        self._learn_content_layout.addWidget(
            self._cards_outer,
            1,
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
        )

        # --- NAV BUTTONS ---
        nav = QHBoxLayout()
        nav.setContentsMargins(0, 0, 0, 0)
        nav.setSpacing(18)

        self._btn_prev_img = ImageButton(self._learn_cards_prev_path())
        self._btn_next_img = ImageButton(self._learn_cards_next_path())

        self._btn_prev_img.clicked.connect(lambda: (self._click(), self._show_previous()))
        self._btn_next_img.clicked.connect(lambda: (self._click(), self._show_next()))

        nav.addWidget(self._btn_prev_img, 0, Qt.AlignmentFlag.AlignLeft)
        nav.addStretch(1)
        nav.addWidget(self._btn_next_img, 0, Qt.AlignmentFlag.AlignRight)

        self._learn_content_layout.addLayout(nav)
        return page

    def _apply_cards_scaling(self):
        """Scale learn-card layout and navigation buttons on resize."""
        w = max(1, self.width())
        h = max(1, self.height())

        # Bottom buttons scale (keep large pill look)
        if self._btn_prev_img and self._btn_next_img:
            bw = _clamp(int(w * 0.18), 160, 260)
            bh = _clamp(int(h * 0.095), 56, 100)
            self._btn_prev_img.set_scale(bw, bh)
            self._btn_next_img.set_scale(bw, bh)

        # Header sizes (centered on background)
        header_title_px = _clamp(int(h * 0.085), 40, 88)
        header_sub_px = _clamp(int(h * 0.042), 20, 36)

        # Base section sizes (will be scaled down for long text)
        base_header_px = _clamp(int(h * 0.036), 18, 30)
        base_body_px = max(16, base_header_px - 1)

        # Base term size (intentionally larger for readability)
        base_term_px = _clamp(int(h * 0.10), 48, 110)

        def set_font(label: QLabel | None, px: int, bold: bool = True):
            if not label:
                return
            f = label.font()
            f.setPixelSize(px)
            f.setBold(bold)
            label.setFont(f)

        set_font(self._cards_header_title, header_title_px, True)
        set_font(self._cards_header_subtitle, header_sub_px, True)
        if self._cards_header_title:
            f = self._cards_header_title.font()
            f.setWeight(QFont.Weight.Black)
            self._cards_header_title.setFont(f)

        # Content side margins
        percentage = 0.10 if w > 1200 else (0.08 if w > 800 else 0.06)
        margin_x = int(w * percentage)

        if self._learn_content_layout:
            self._learn_content_layout.setContentsMargins(margin_x, 0, margin_x, 0)
            self._learn_content_layout.setSpacing(_clamp(int(h * 0.020), 10, 20))

        # Card size: slightly larger to fit long text cleanly
        outer_w = _clamp(int(w * 0.66), 440, 1320)
        outer_h = _clamp(int(h * 0.48), 300, 760)

        # Strong rounded frame
        radius = _clamp(int(min(outer_w, outer_h) * 0.11), 34, 50)
        frame = _clamp(int(min(outer_w, outer_h) * 0.065), 16, 32)

        if self._cards_outer:
            self._cards_outer.setFixedSize(outer_w, outer_h)
            # vivid turquoise frame like reference
            self._cards_outer.setStyleSheet(f"background: #5AD6E6; border-radius: {radius}px;")

        if self._cards_outer_layout:
            self._cards_outer_layout.setContentsMargins(frame, frame, frame, frame)

        if self._cards_header_wrap:
            self._cards_header_wrap.setFixedWidth(outer_w)
        if self._cards_header_title:
            self._cards_header_title.setFixedWidth(outer_w)
        if self._cards_header_subtitle:
            self._cards_header_subtitle.setFixedWidth(outer_w)

        if isinstance(self._cards_card, StitchedCard):
            inner_radius = max(12, radius - int(frame * 0.55))
            stitch_inset = _clamp(int(frame * 0.60), 10, 16)
            stitch_thickness = _clamp(int(frame * 0.22), 3, 5)
            seg_len = _clamp(int(outer_w * 0.048), 16, 32)
            gap = _clamp(int(seg_len * 0.65), 10, 20)
            self._cards_card.set_style(inner_radius, stitch_inset, stitch_thickness, seg_len, gap)

        content_w = None
        content_h = None
        if self._cards_layout:
            content_pad_x = _clamp(int(outer_w * 0.060), 22, 46)
            content_pad_y = _clamp(int(outer_h * 0.075), 18, 40)
            self._cards_layout.setContentsMargins(content_pad_x, content_pad_y, content_pad_x, content_pad_y)
            self._cards_layout.setSpacing(_clamp(int(h * 0.018), 12, 20))

            content_w = max(1, (outer_w - (frame * 2)) - (content_pad_x * 2))
            content_h = max(1, (outer_h - (frame * 2)) - (content_pad_y * 2))
            if self._cards_term:
                self._cards_term.setFixedWidth(content_w)

        term_px = base_term_px
        header_px = base_header_px
        body_px = base_body_px
        if content_w and content_h:
            term_px, header_px, body_px = self._fit_card_text_sizes(
                content_w,
                content_h,
                base_term_px,
                base_header_px,
                base_body_px,
            )

        self._cards_header_px = header_px
        self._cards_body_px = body_px
        set_font(self._cards_term, term_px, True)

        if self.level_entries:
            self._update_level_display()

    def _sync_section_label_sizes(self, content_w: int | None = None) -> None:
        """Ensure section labels have enough width/height to display full rich text."""
        labels = (self._cards_def, self._cards_ex, self._cards_syn)

        if content_w is None and self._cards_card and self._cards_layout:
            left, _, right, _ = self._cards_layout.getContentsMargins()
            content_w = max(1, self._cards_card.width() - left - right)

        if not content_w:
            return

        for label in labels:
            if not label:
                continue
            label.setFixedWidth(content_w)
            doc = QTextDocument()
            doc.setDefaultFont(label.font())
            doc.setHtml(label.text())
            doc.setTextWidth(content_w)
            height = int(doc.size().height()) + 6
            if height > 0:
                label.setMinimumHeight(height)

    def show_level_learn(self, level: int):
        """Load and display learn cards for a level."""
        self.current_level = level
        self.level_entries = self.db.get_words_for_level(self.module_key, level)

        if not self.level_entries:
            self.level_entries = [{
                "term": "No data",
                "definition": "No terms found for this level.",
                "example": "",
                "synonyms": "",
            }]

        self.level_index = 0

        if self._cards_header_title:
            self._cards_header_title.setText(f"{self.module_display_name} - Level {level} Terms")

        self._update_level_display()
        self._apply_cards_scaling()
        self.stack.setCurrentWidget(self.level_learn_page)

    def _format_card_section_html(
        self,
        label: str,
        value: str,
        header_px: int,
        body_px: int,
        fallback: str = "-",
    ) -> str:
        """Format a section with header + body using explicit sizes."""
        raw = (value or "").strip()
        if not raw:
            raw = fallback
        safe_value = html.escape(raw)
        font_family = "Fredoka, Baloo 2, Nunito, Comic Sans MS, Arial Rounded MT Bold, Segoe UI"
        return (
            f"<div style='line-height: 1.2; font-family: {font_family};'>"
            f"<span style='color: #8D5A5A; font-weight: 900; font-size: {int(header_px)}px;'>"
            f"{label}:</span><br>"
            f"<span style='color: #000000; font-weight: 800; font-size: {int(body_px)}px; display: block;'>"
            f"{safe_value}</span></div>"
        )

    def _format_card_section(self, label: str, value: str, fallback: str = "-") -> str:
        """Format a section with header + body using the current sizing."""
        header_px = self._cards_header_px or 30
        # body should be very close to header size (reference)
        body_px = self._cards_body_px or max(18, header_px - 1)
        return self._format_card_section_html(label, value, header_px, body_px, fallback)

    def _measure_rich_text_height(self, html_text: str, width: int) -> int:
        """Measure rich text height for a given width."""
        doc = QTextDocument()
        doc.setHtml(html_text)
        doc.setTextWidth(max(1, int(width)))
        return int(doc.size().height())

    def _measure_term_height(self, text: str, width: int, term_px: int) -> int:
        """Measure the term label height for a given width and font size."""
        if not text:
            return 0
        font = QFont(self._cards_term.font()) if self._cards_term else QFont()
        font.setPixelSize(int(term_px))
        fm = QFontMetrics(font)
        flags = int(Qt.TextFlag.TextWordWrap) | int(Qt.AlignmentFlag.AlignHCenter)
        rect = fm.boundingRect(
            0,
            0,
            max(1, int(width)),
            10000,
            flags,
            text,
        )
        return int(rect.height())

    def _estimate_card_content_height(
        self,
        content_w: int,
        term_px: int,
        header_px: int,
        body_px: int,
    ) -> int:
        """Estimate total content height for the current card text."""
        term = ""
        d = ""
        e = ""
        s = ""
        if self.level_entries and self.level_index < len(self.level_entries):
            entry = self.level_entries[self.level_index]
            term = entry.get("term", "") or ""
            d = entry.get("definition", "") or ""
            e = entry.get("example", "") or ""
            s = entry.get("synonyms", "") or ""

        term_h = self._measure_term_height(term, content_w, term_px)
        def_h = self._measure_rich_text_height(
            self._format_card_section_html("Definition", d, header_px, body_px),
            content_w,
        )
        ex_h = self._measure_rich_text_height(
            self._format_card_section_html("Example", e, header_px, body_px),
            content_w,
        )
        syn_h = self._measure_rich_text_height(
            self._format_card_section_html("Synonyms", s, header_px, body_px),
            content_w,
        )

        spacing = self._cards_layout.spacing() if self._cards_layout else 0
        return term_h + def_h + ex_h + syn_h + (spacing * 3)

    def _fit_card_text_sizes(
        self,
        content_w: int,
        content_h: int,
        base_term_px: int,
        base_header_px: int,
        base_body_px: int,
    ) -> tuple[int, int, int]:
        """Scale text sizes down if wrapped lines exceed available space."""
        term_px = int(base_term_px)
        header_px = int(base_header_px)
        body_px = int(base_body_px)

        min_header = 16
        min_body = 15
        min_term = max(28, min_header + 10)

        for _ in range(6):
            required = self._estimate_card_content_height(content_w, term_px, header_px, body_px)
            if required <= content_h:
                break
            scale = content_h / max(required, 1)
            scale = max(0.82, min(0.96, scale))
            header_px = max(min_header, int(header_px * scale))
            body_px = max(min_body, int(body_px * scale))
            term_px = max(min_term, int(term_px * max(scale, 0.90)))

        term_px = max(term_px, header_px + 12)
        body_px = max(min_body, min(body_px, header_px))
        return term_px, header_px, body_px

    def _update_level_display(self):
        """Render the current card contents."""
        entry = self.level_entries[self.level_index]

        term = entry.get("term", "")
        d = entry.get("definition", "")
        e = entry.get("example", "")
        s = entry.get("synonyms", "")

        if self._cards_term:
            self._cards_term.setText(term)

        if self._cards_def:
            self._cards_def.setText(self._format_card_section("Definition", d))

        if self._cards_ex:
            self._cards_ex.setText(self._format_card_section("Example", e))

        if self._cards_syn:
            self._cards_syn.setText(self._format_card_section("Synonyms", s))

        self._sync_section_label_sizes()

        if self._btn_prev_img:
            self._btn_prev_img.setEnabled(self.level_index > 0)
        if self._btn_next_img:
            self._btn_next_img.setEnabled(self.level_index < len(self.level_entries) - 1)

    def _show_previous(self):
        """Show the previous card if available."""
        if self.level_index > 0:
            self.level_index -= 1
            self._update_level_display()

    def _show_next(self):
        """Show the next card if available."""
        if self.level_index < len(self.level_entries) - 1:
            self.level_index += 1
            self._update_level_display()

    def on_progress_changed(self):
        """Refresh UI when level progress updates."""
        self.refresh_learn_level_buttons()
        self.refresh_topbars()
        self._apply_learn_levels_scaling()
        self._apply_cards_scaling()
