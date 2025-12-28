from __future__ import annotations

import inspect
from pathlib import Path

from PyQt6.QtCore import Qt, QRect, QSize
from PyQt6.QtGui import QPixmap, QPainter, QIcon, QFont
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

from pratigo.modules.questions_page import QuestionsPage
from pratigo.ui.top_bar import TopBar
from pratigo.ui.image_button import ImageButton


class BackgroundPage(QWidget):
    """
    Background image 'cover' (no squeezing) for module MAIN menu page only.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bg_path: Path | None = None
        self._bg_pixmap: QPixmap | None = None
        self._bg_enabled: bool = False
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def set_background_path(self, image_path: Path | None):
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
    Uses image background for MAIN module menu.
    Uses your image-based TopBar everywhere.
    """

    def __init__(
        self,
        db,
        module_key: str,
        module_display_name: str,
        subtitle_text: str,
        go_back_callback,
        audio=None,
        open_settings_callback=None,
        open_profile_callback=None,
        get_avatar_path=None,
        go_home_callback=None,
        parent=None,
    ):
        super().__init__(parent)

        self.db = db
        self.module_key = module_key
        self.module_display_name = module_display_name
        self.subtitle_text = subtitle_text
        self.go_back_callback = go_back_callback
        self.audio = audio

        self.open_settings_callback = open_settings_callback
        self.open_profile_callback = open_profile_callback
        self.get_avatar_path = get_avatar_path
        self.go_home_callback = go_home_callback or go_back_callback

        self.setObjectName(f"ModuleRoot_{self.module_key}")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self._apply_module_background(self)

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
        self._lvl_available_grid: QGridLayout | None = None
        self._lvl_right_mascot_label: QLabel | None = None
        self._lvl_right_mascot_pm: QPixmap | None = None
        self._lvl_learn_text_label: QLabel | None = None
        self._lvl_learn_text_pm: QPixmap | None = None
        self._lvl_grid_wrap: QWidget | None = None

        # learn cards UI refs
        self._cards_header_title: QLabel | None = None
        self._cards_header_subtitle: QLabel | None = None
        self._cards_card: QWidget | None = None
        self._cards_term: QLabel | None = None
        self._cards_def: QLabel | None = None
        self._cards_ex: QLabel | None = None
        self._cards_syn: QLabel | None = None
        self._btn_prev_img: ImageButton | None = None
        self._btn_next_img: ImageButton | None = None
        self._learn_page_layout: QVBoxLayout | None = None

        main_layout = QVBoxLayout(self)
        self.stack = QStackedLayout()
        main_layout.addLayout(self.stack)

        self.main_menu_page = self._build_main_menu_page()
        self.learn_levels_page = self._build_learn_levels_page()
        self.level_learn_page = self._build_level_learn_page()

        self._apply_module_background(self.learn_levels_page)
        self._apply_module_background(self.level_learn_page)

        qp_kwargs = dict(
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

        try:
            sig = inspect.signature(QuestionsPage.__init__)
            for k in list(qp_kwargs.keys()):
                if k not in sig.parameters:
                    qp_kwargs.pop(k, None)
        except Exception:
            pass

        self.questions_page = QuestionsPage(**qp_kwargs)

        try:
            self._apply_module_background(self.questions_page)
        except Exception:
            pass

        self.stack.addWidget(self.main_menu_page)
        self.stack.addWidget(self.learn_levels_page)
        self.stack.addWidget(self.level_learn_page)
        self.stack.addWidget(self.questions_page)

        self.stack.setCurrentWidget(self.main_menu_page)

        self._topbars: list[TopBar] = []
        self._collect_topbars()

    # -----------------------
    # Shadow helpers
    # -----------------------
    def _apply_soft_shadow(self, widget: QWidget, blur: int = 28, y: int = 10, alpha: int = 60):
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
    # module background color
    # -----------------------
    def _module_bg_rgba(self) -> str:
        if self.module_key == "law":
            return "rgb(255, 233, 221)"
        if self.module_key == "medical":
            return "rgb(197, 246, 227)"
        if self.module_key == "technical_services":
            return "rgb(238, 222, 251)"
        return "rgb(245, 245, 245)"

    def _apply_module_background(self, widget: QWidget):
        try:
            widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            bg = self._module_bg_rgba()
            widget.setStyleSheet((widget.styleSheet() or "") + f"\nbackground-color: {bg};\n")
        except Exception:
            pass

    # -----------------------
    # helpers
    # -----------------------
    def _click(self):
        if self.audio:
            self.audio.play_click()

    def _get_avatar_path(self):
        if callable(self.get_avatar_path):
            return self.get_avatar_path()
        return None

    def _go_home(self):
        self._click()
        if callable(self.go_home_callback):
            self.go_home_callback()

    def _open_settings(self):
        self._click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    def _open_profile(self):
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
        tb = TopBar(
            title=title,
            on_back=on_back,
            on_open_profile=self._open_profile,
            on_open_settings=self._open_settings,
            get_avatar_path=self._get_avatar_path,
            on_logo_clicked=self._go_home,
            get_logo_path=self._get_logo_path,
        )
        return tb

    def _collect_topbars(self):
        self._topbars = []
        for page in (self.main_menu_page, self.learn_levels_page, self.level_learn_page, self.questions_page):
            tb = page.findChild(TopBar, "TopBarInstance")
            if tb:
                self._topbars.append(tb)

    # -----------------------
    # assets helpers
    # -----------------------
    def _assets_dir(self) -> Path:
        base = Path(__file__).resolve().parents[1]  # .../src/pratigo
        return base / "assets"

    def _get_logo_path(self):
        """
        Try multiple possible logo names.
        If none found -> return None (TopBar will fallback to its default logo).
        """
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
        bg_dir = self._assets_dir() / "backgrounds"
        if not bg_dir.exists():
            return None

        if self.module_key == "law":
            p = bg_dir / "law_bg.png"
            return p if p.exists() else None
        if self.module_key == "medical":
            p = bg_dir / "medical_bg.png"
            return p if p.exists() else None
        if self.module_key == "technical_services":
            p = bg_dir / "technical_bg.png"
            return p if p.exists() else None

        return None

    def _buttons_dir(self) -> Path:
        return self._assets_dir() / "page_main_base_buttons"

    def _mascot_skin_path(self) -> Path | None:
        skins = self._assets_dir() / "mascot_skins"
        if not skins.exists():
            return None

        if self.module_key == "law":
            p = skins / "law_skin.png"
            return p if p.exists() else None
        if self.module_key == "medical":
            p = skins / "medical_skin.png"
            return p if p.exists() else None
        if self.module_key == "technical_services":
            p = skins / "technical_services_skin.png"
            return p if p.exists() else None

        return None

    def _levels_assets_dir(self) -> Path:
        return self._assets_dir() / "levels_screen"

    def _levels_learn_text_path(self) -> Path | None:
        base = self._levels_assets_dir()
        if self.module_key == "law":
            p = base / "law_learn_text.png"
            return p if p.exists() else None
        if self.module_key == "medical":
            p = base / "medical_learn_text.png"
            return p if p.exists() else None
        if self.module_key == "technical_services":
            p = base / "technical_services_learn_text.png"
            return p if p.exists() else None
        return None

    def _levels_screen_mascot_path(self) -> Path | None:
        p = self._assets_dir() / "mascot_skins" / "levels_screen_skin.png"
        return p if p.exists() else None

    def _learn_cards_dir(self) -> Path:
        return self._assets_dir() / "learn_cards"

    def _learn_cards_prev_path(self) -> Path:
        return self._learn_cards_dir() / "previous_button.png"

    def _learn_cards_next_path(self) -> Path:
        return self._learn_cards_dir() / "next_button.png"

    def _resolve_level_image_path(self, lvl: int, is_unlocked: bool) -> Path | None:
        """
        OS independent + case-insensitive resolve for level tiles.
        Prevents 'works on my machine' issue across Windows vs macOS/Linux.
        """
        base = self._levels_assets_dir()
        folder = "available" if is_unlocked else "locked"
        suffix = "available" if is_unlocked else "locked"
        expected = f"level_{lvl}_{suffix}.png"

        direct = base / folder / expected
        if direct.exists():
            return direct

        # Case-insensitive fallback (macOS/Linux safety)
        target_dir = base / folder
        if target_dir.exists():
            wanted = expected.lower()
            for p in target_dir.iterdir():
                if p.is_file() and p.name.lower() == wanted:
                    return p

        return None

    # -----------------------
    # transparency helpers
    # -----------------------
    def _make_transparent_widget(self, w: QWidget):
        w.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        w.setStyleSheet((w.styleSheet() or "") + "\nbackground: transparent;\n")

    # =========================================================
    # PAGE 0: MAIN MENU
    # =========================================================
    def _build_main_menu_page(self) -> QWidget:
        page = BackgroundPage()
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        page.setStyleSheet("background: transparent;")

        outer = QVBoxLayout(page)
        outer.setContentsMargins(18, 14, 18, 18)
        outer.setSpacing(14)

        tb = self._make_topbar(title="", on_back=None)
        tb.setObjectName("TopBarInstance")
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
        super().resizeEvent(event)
        self._apply_main_menu_scaling()
        self._apply_learn_levels_scaling()
        self._apply_cards_scaling()

    # =========================================================
    # DB PROGRESS / UNLOCK HELPERS
    # =========================================================
    def _db_get_max_unlocked_level(self) -> int:
        candidates = [
            ("get_max_unlocked_level", (self.module_key,)),
            ("get_unlocked_level", (self.module_key,)),
            ("get_current_level", (self.module_key,)),
            ("get_level", (self.module_key,)),
            ("get_module_level", (self.module_key,)),
            ("get_progress_level", (self.module_key,)),
        ]

        for name, args in candidates:
            try:
                fn = getattr(self.db, name, None)
                if callable(fn):
                    val = fn(*args)
                    if isinstance(val, int) and val >= 1:
                        return val
            except Exception:
                pass

        candidates2 = [
            ("get_progress", (self.module_key,)),
            ("get_module_progress", (self.module_key,)),
            ("get_user_progress", (self.module_key,)),
        ]
        for name, args in candidates2:
            try:
                fn = getattr(self.db, name, None)
                if callable(fn):
                    data = fn(*args)
                    if isinstance(data, dict):
                        for k in ("level", "current_level", "unlocked_level", "max_level"):
                            if k in data and isinstance(data[k], int) and data[k] >= 1:
                                return data[k]
            except Exception:
                pass

        return 1

    def _is_level_unlocked(self, level: int) -> bool:
        if level <= 1:
            return True
        max_lvl = self._db_get_max_unlocked_level()
        return level <= max_lvl

    # =========================================================
    # PAGE 1: LEARN LEVEL SELECT
    # =========================================================
    def _build_learn_levels_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(18, 14, 18, 18)
        outer.setSpacing(10)

        tb = self._make_topbar(title="", on_back=lambda: self.stack.setCurrentWidget(self.main_menu_page))
        tb.setObjectName("TopBarInstance")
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
                self._lvl_learn_text_pm = pm  # FIX: keep reference for scaling
                self._lvl_learn_text_label.setPixmap(pm)
        outer.addWidget(self._lvl_learn_text_label)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(22)
        outer.addLayout(body, 1)

        left = QWidget()
        self._make_transparent_widget(left)
        left.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left.setMinimumWidth(520)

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
        grid.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._lvl_available_grid = grid

        positions = {
            1: (0, 0), 2: (0, 1), 3: (0, 2),
            4: (1, 0), 5: (1, 1), 6: (1, 2),
            7: (2, 0), 8: (2, 1), 9: (2, 2), 10: (2, 3),
        }

        self.learn_level_tiles = {}

        for lvl in range(1, 11):
            try:
                is_unlocked = self._is_level_unlocked(lvl)
            except Exception:
                is_unlocked = (lvl == 1)

            img_path = self._resolve_level_image_path(lvl, is_unlocked)

            btn = QPushButton()
            btn.setFixedSize(140, 95)
            btn.setStyleSheet("background: transparent; border: none;")

            if is_unlocked:
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.clicked.connect(lambda _, x=lvl: (self._click(), self.show_level_learn(x)))
            else:
                btn.setCursor(Qt.CursorShape.ForbiddenCursor)
                btn.clicked.connect(lambda: self._click())

            if img_path and img_path.exists():
                pix = QPixmap(str(img_path))
                if not pix.isNull():
                    btn.setIcon(QIcon(pix))
                    btn.setIconSize(QSize(140, 95))
                else:
                    btn.setText(f"ERR {lvl}")
                    btn.setStyleSheet("background: orange; color: black; border-radius: 10px;")
            else:
                # Debug fallback: indicates missing assets on that machine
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
        Re-apply lock/unlock icons based on current DB progress.
        """
        for lvl, btn in self.learn_level_tiles.items():
            if not isinstance(btn, QPushButton):
                continue
            is_unlocked = self._is_level_unlocked(lvl)
            img_path = self._resolve_level_image_path(lvl, is_unlocked)

            # reconnect behaviour is heavy; we keep existing connections
            btn.setCursor(Qt.CursorShape.PointingHandCursor if is_unlocked else Qt.CursorShape.ForbiddenCursor)

            if img_path and img_path.exists():
                pix = QPixmap(str(img_path))
                if not pix.isNull():
                    btn.setText("")
                    btn.setStyleSheet("background: transparent; border: none;")
                    btn.setIcon(QIcon(pix))
                else:
                    btn.setText(f"ERR {lvl}")
                    btn.setStyleSheet("background: orange; color: black; border-radius: 10px;")
            else:
                btn.setText(f"L-{lvl}")
                btn.setStyleSheet("background: red; color: white; font-weight: bold; border-radius: 10px;")

    def _apply_learn_levels_scaling(self):
        w = max(1, self.width())
        h = max(1, self.height())

        btn_w = max(100, min(160, int(w * 0.13)))
        btn_h = max(60, min(100, int(h * 0.10)))

        for _, tile in self.learn_level_tiles.items():
            if isinstance(tile, QPushButton):
                tile.setFixedSize(btn_w, btn_h)
                tile.setIconSize(QSize(btn_w, btn_h))
            elif hasattr(tile, "set_scale"):
                tile.set_scale(btn_w, btn_h)

        if self._lvl_learn_text_label and self._lvl_learn_text_pm and not self._lvl_learn_text_pm.isNull():
            target_w = max(300, min(int(w * 0.60), 800))
            target_h = max(60, min(int(h * 0.14), 150))
            pm = self._lvl_learn_text_pm.scaled(
                QSize(target_w, target_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._lvl_learn_text_label.setPixmap(pm)

        if self._lvl_right_mascot_label and self._lvl_right_mascot_pm and not self._lvl_right_mascot_pm.isNull():
            target_w = int(w * 0.24)
            target_h = int(h * 0.60)

            pm = self._lvl_right_mascot_pm.scaled(
                QSize(target_w, target_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._lvl_right_mascot_label.setPixmap(pm)

    def open_learn_levels(self):
        self.refresh_learn_level_buttons()
        self._apply_learn_levels_scaling()
        self.stack.setCurrentWidget(self.learn_levels_page)

    # =========================================================
    # PAGE 2: LEARN TERMS (LEARN CARDS)
    # =========================================================
    def _build_level_learn_page(self) -> QWidget:
        page = QWidget()

        self._learn_page_layout = QVBoxLayout(page)
        self._learn_page_layout.setContentsMargins(18, 14, 18, 18)
        self._learn_page_layout.setSpacing(14)

        tb = self._make_topbar("", on_back=lambda: self.stack.setCurrentWidget(self.learn_levels_page))
        tb.setObjectName("TopBarInstance")
        try:
            tb.set_back_visible(True)
        except Exception:
            pass
        self._learn_page_layout.addWidget(tb)

        header = QWidget()
        header.setStyleSheet("""
            QWidget {
                background: rgba(255,255,255,245);
                border-radius: 22px;
            }
        """)
        self._apply_soft_shadow(header, blur=30, y=10, alpha=55)

        header_lay = QVBoxLayout(header)
        header_lay.setContentsMargins(22, 16, 22, 16)
        header_lay.setSpacing(6)

        self._cards_header_title = QLabel("Medical - Level -1 Terms")
        self._cards_header_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)

        title_font = QFont()
        title_font.setFamilies(["Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        title_font.setPointSize(28)
        title_font.setBold(True)
        self._cards_header_title.setFont(title_font)
        self._cards_header_title.setStyleSheet("color: #0b0b0b;")

        self._cards_header_subtitle = QLabel("Study these key terms before starting the question.")
        self._cards_header_subtitle.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        sub_font = QFont()
        sub_font.setFamilies(["Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        sub_font.setPointSize(16)
        sub_font.setBold(True)
        self._cards_header_subtitle.setFont(sub_font)
        self._cards_header_subtitle.setStyleSheet("color: #0b0b0b;")
        self._cards_header_subtitle.setWordWrap(True)

        header_lay.addWidget(self._cards_header_title)
        header_lay.addWidget(self._cards_header_subtitle)
        self._learn_page_layout.addWidget(header)

        self._cards_card = QWidget()
        self._cards_card.setStyleSheet("""
            QWidget {
                background: rgba(255,255,255,245);
                border-radius: 26px;
            }
        """)
        self._apply_soft_shadow(self._cards_card, blur=36, y=12, alpha=55)
        self._cards_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        card_lay = QVBoxLayout(self._cards_card)
        card_lay.setContentsMargins(34, 28, 34, 28)
        card_lay.setSpacing(16)

        self._cards_term = QLabel("symptom")
        self._cards_term.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        term_font = QFont()
        term_font.setFamilies(["Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        term_font.setPointSize(26)
        term_font.setBold(True)
        self._cards_term.setFont(term_font)
        self._cards_term.setStyleSheet("color: #0b0b0b;")
        card_lay.addWidget(self._cards_term)

        body_font = QFont()
        body_font.setFamilies(["Comic Sans MS", "Arial Rounded MT Bold", "Segoe UI"])
        body_font.setPointSize(14)
        body_font.setBold(True)

        self._cards_def = QLabel()
        self._cards_def.setFont(body_font)
        self._cards_def.setWordWrap(True)
        self._cards_def.setStyleSheet("color: #0b0b0b;")
        card_lay.addWidget(self._cards_def)

        self._cards_ex = QLabel()
        self._cards_ex.setFont(body_font)
        self._cards_ex.setWordWrap(True)
        self._cards_ex.setStyleSheet("color: #0b0b0b;")
        card_lay.addWidget(self._cards_ex)

        self._cards_syn = QLabel()
        self._cards_syn.setFont(body_font)
        self._cards_syn.setWordWrap(True)
        self._cards_syn.setStyleSheet("color: #0b0b0b;")
        card_lay.addWidget(self._cards_syn)

        self._learn_page_layout.addWidget(self._cards_card, 1)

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

        self._learn_page_layout.addLayout(nav)

        return page

    def _apply_cards_scaling(self):
        w = max(1, self.width())
        h = max(1, self.height())

        if self._btn_prev_img and self._btn_next_img:
            bw = max(160, min(260, int(w * 0.20)))
            bh = max(70, min(120, int(h * 0.12)))
            self._btn_prev_img.set_scale(bw, bh)
            self._btn_next_img.set_scale(bw, bh)

        percentage = 0.15 if w > 1200 else (0.10 if w > 800 else 0.05)
        margin_x = int(w * percentage)

        if self._learn_page_layout:
            self._learn_page_layout.setContentsMargins(margin_x, 14, margin_x, 18)

    def show_level_learn(self, level: int):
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
            self._cards_header_title.setText(f"{self.module_display_name} - Level -{level} Terms")

        self._update_level_display()
        self._apply_cards_scaling()
        self.stack.setCurrentWidget(self.level_learn_page)

    def _update_level_display(self):
        entry = self.level_entries[self.level_index]

        term = entry.get("term", "")
        d = entry.get("definition", "")
        e = entry.get("example", "")
        s = entry.get("synonyms", "")

        if self._cards_term:
            self._cards_term.setText(term)

        if self._cards_def:
            self._cards_def.setText(f"Definition:\n{d}")

        if self._cards_ex:
            self._cards_ex.setText(f"Example:\n{e}" if e else "Example:\n—")

        if self._cards_syn:
            self._cards_syn.setText(f"Synonyms:\n{s}" if s else "Synonyms:\n—")

        if self._btn_prev_img:
            self._btn_prev_img.setEnabled(self.level_index > 0)
        if self._btn_next_img:
            self._btn_next_img.setEnabled(self.level_index < len(self.level_entries) - 1)

    def _show_previous(self):
        if self.level_index > 0:
            self.level_index -= 1
            self._update_level_display()

    def _show_next(self):
        if self.level_index < len(self.level_entries) - 1:
            self.level_index += 1
            self._update_level_display()

    def on_progress_changed(self):
        self.refresh_learn_level_buttons()
        self.refresh_topbars()
        self._apply_learn_levels_scaling()
        self._apply_cards_scaling()
