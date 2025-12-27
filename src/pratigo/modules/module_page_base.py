from __future__ import annotations

import inspect
from pathlib import Path

from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QPixmap, QPainter
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout,
    QGraphicsDropShadowEffect,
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
    def _apply_soft_shadow(self, widget: QWidget, blur: int = 22, y: int = 8, alpha: int = 70):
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
    # module background color (ONLY for non-image pages)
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
    # assets helpers (YOUR STRUCTURE)
    # -----------------------
    def _assets_dir(self) -> Path:
        base = Path(__file__).resolve().parents[1]  # .../src/pratigo
        return base / "assets"

    def _get_logo_path(self):
        # Your topbar logo is here:
        p = self._assets_dir() / "topbar" / "topbar_app_logo.png"
        return p if p.exists() else None

    def _find_background_for_module(self) -> Path | None:
        bg_dir = self._assets_dir() / "backgrounds"
        if not bg_dir.exists():
            return None

        candidates = [
            bg_dir / f"{self.module_key}.png",
            bg_dir / f"{self.module_key}_bg.png",
            bg_dir / f"{self.module_key}_background.png",
            bg_dir / f"{self.module_key}-bg.png",
        ]
        for p in candidates:
            if p.exists():
                return p
        return None

    def _buttons_dir(self) -> Path:
        return self._assets_dir() / "buttons"

    # =========================================================
    # PAGE 0: MAIN MENU (IMAGE BACKGROUND + IMAGE BUTTONS)
    # =========================================================
    def _build_main_menu_page(self) -> QWidget:
        page = BackgroundPage()
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # TopBar (image-based)
        tb = self._make_topbar("Pratigo")
        tb.setObjectName("TopBarInstance")
        tb.set_back_visible(True)  # in module pages you want BACK visible
        outer.addWidget(tb)

        # Stack: background + overlay buttons (so background stays as you designed)
        stack_host = QWidget()
        stack = QStackedLayout(stack_host)
        stack.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(stack_host, 1)

        # Background layer (the BackgroundPage itself paints, so we just add a spacer widget)
        bg_layer = QWidget()
        bg_layer.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        stack.addWidget(bg_layer)

        # Overlay
        overlay = QWidget()
        overlay.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        stack.addWidget(overlay)

        ov = QVBoxLayout(overlay)
        ov.setContentsMargins(0, 0, 0, 0)
        ov.setSpacing(0)

        ov.addStretch()

        center_row = QHBoxLayout()
        center_row.setContentsMargins(0, 0, 0, 0)
        center_row.addStretch()

        col = QVBoxLayout()
        col.setSpacing(26)

        btn_dir = self._buttons_dir()
        learn_png = btn_dir / "learn.png"
        questions_png = btn_dir / "questions.png"
        back_png = btn_dir / "back_to_main.png"

        # Image buttons (size comes from PNG itself)
        btn_learn = ImageButton(learn_png)
        btn_questions = ImageButton(questions_png)
        btn_back_main = ImageButton(back_png)

        btn_learn.clicked.connect(lambda: (self._click(), self.open_learn_levels()))
        btn_questions.clicked.connect(lambda: (self._click(), self.stack.setCurrentWidget(self.questions_page)))
        btn_back_main.clicked.connect(lambda: (self._click(), self.go_back_callback()))

        col.addWidget(btn_learn, 0, Qt.AlignmentFlag.AlignCenter)
        col.addWidget(btn_questions, 0, Qt.AlignmentFlag.AlignCenter)
        col.addSpacing(16)
        col.addWidget(btn_back_main, 0, Qt.AlignmentFlag.AlignCenter)

        center_row.addLayout(col)
        center_row.addStretch()
        ov.addLayout(center_row)

        ov.addStretch()

        # Apply background image based on module key
        bg = self._find_background_for_module()
        if bg is not None:
            page.set_background_path(bg)

        return page

    # =========================================================
    # PAGE 1: LEARN LEVEL SELECT (KEEP AS CODE UI FOR NOW)
    # =========================================================
    def _build_learn_levels_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 18)
        layout.setSpacing(12)

        tb = self._make_topbar("Pratigo")
        tb.setObjectName("TopBarInstance")
        layout.addWidget(tb)

        info = QLabel("Unlocked levels are active; others are locked.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        self.learn_level_buttons: dict[int, QPushButton] = {}
        for lvl in range(1, 11):
            btn = QPushButton(f"Level {lvl}")
            btn.setMinimumHeight(44)
            self._apply_soft_shadow(btn, blur=22, y=8, alpha=55)
            btn.clicked.connect(lambda _, x=lvl: (self._click(), self.show_level_learn(x)))
            layout.addWidget(btn)
            self.learn_level_buttons[lvl] = btn

        layout.addStretch()
        return page

    def open_learn_levels(self):
        self.refresh_learn_level_buttons()
        self.stack.setCurrentWidget(self.learn_levels_page)

    def refresh_learn_level_buttons(self):
        available_levels = set(self.db.get_available_levels(self.module_key))
        unlocked_levels = set(self.db.get_unlocked_levels(self.module_key))

        for lvl, btn in self.learn_level_buttons.items():
            has_words = lvl in available_levels
            is_unlocked = lvl in unlocked_levels
            enabled = has_words and is_unlocked
            btn.setEnabled(enabled)
            btn.setText(f"Level {lvl} – available" if enabled else f"Level {lvl} – locked")

    # =========================================================
    # PAGE 2: LEARN TERMS (KEEP AS CODE UI FOR NOW)
    # =========================================================
    def _build_level_learn_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 14, 18, 18)
        layout.setSpacing(12)

        tb = self._make_topbar("Pratigo")
        tb.setObjectName("TopBarInstance")
        layout.addWidget(tb)

        self.level_title_label = QLabel("Level Terms")
        f = self.level_title_label.font()
        f.setPointSize(18)
        f.setBold(True)
        self.level_title_label.setFont(f)
        self.level_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.level_title_label)

        info = QLabel("Study these key terms before starting the questions.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        card = QWidget()
        card.setProperty("class", "Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(10)
        self._apply_soft_shadow(card, blur=34, y=12, alpha=55)

        self.term_label = QLabel()
        tf = self.term_label.font()
        tf.setPointSize(26)
        tf.setBold(True)
        self.term_label.setFont(tf)
        self.term_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.term_label)

        self.definition_label = QLabel()
        self.definition_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.definition_label.setWordWrap(True)
        card_layout.addWidget(self.definition_label)

        self.example_label = QLabel()
        self.example_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.example_label.setWordWrap(True)
        card_layout.addWidget(self.example_label)

        self.synonyms_label = QLabel()
        self.synonyms_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.synonyms_label.setWordWrap(True)
        card_layout.addWidget(self.synonyms_label)

        layout.addWidget(card)
        layout.addStretch()

        nav = QHBoxLayout()
        self.prev_button = QPushButton("Previous")
        self.next_button = QPushButton("Next")
        self.prev_button.setMinimumHeight(46)
        self.next_button.setMinimumHeight(46)
        self._apply_soft_shadow(self.prev_button, blur=22, y=8, alpha=55)
        self._apply_soft_shadow(self.next_button, blur=22, y=8, alpha=55)
        nav.addWidget(self.prev_button)
        nav.addWidget(self.next_button)
        layout.addLayout(nav)

        self.prev_button.clicked.connect(lambda: (self._click(), self._show_previous()))
        self.next_button.clicked.connect(lambda: (self._click(), self._show_next()))

        back_btn = QPushButton("Back to Levels")
        back_btn.setMinimumHeight(46)
        self._apply_soft_shadow(back_btn, blur=22, y=8, alpha=55)
        back_btn.clicked.connect(lambda: (self._click(), self.stack.setCurrentWidget(self.learn_levels_page)))
        layout.addWidget(back_btn)

        return page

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
        self.level_title_label.setText(f"{self.module_display_name} – Level {level} Terms")
        self._update_level_display()
        self.stack.setCurrentWidget(self.level_learn_page)

    def _update_level_display(self):
        entry = self.level_entries[self.level_index]
        self.term_label.setText(entry.get("term", ""))

        d = entry.get("definition", "")
        e = entry.get("example", "")
        s = entry.get("synonyms", "")

        self.definition_label.setText(f"Definition:\n{d}")
        self.example_label.setText(f"Example:\n{e}" if e else "Example:\n—")
        self.synonyms_label.setText(f"Synonyms:\n{s}" if s else "Synonyms:\n—")

        self.prev_button.setEnabled(self.level_index > 0)
        self.next_button.setEnabled(self.level_index < len(self.level_entries) - 1)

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
