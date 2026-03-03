"""Question flow page including level select, quiz, and results."""

from __future__ import annotations

import traceback
import random
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QMessageBox,
    QHBoxLayout,
    QStackedLayout,
    QLineEdit,
    QGridLayout,
    QProgressBar,
    QGraphicsDropShadowEffect,
    QSizePolicy,
    QFrame,
    QGraphicsOpacityEffect,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QColor, QIcon, QPainter

from pratigo.core import paths
from pratigo.core.constants import MAX_LEVELS, PASS_SCORE
from pratigo.core.module_registry import get_module_spec
from pratigo.ui import theme
from pratigo.ui.question_image_resolver import resolve_question_image_path
from pratigo.ui.top_bar import TopBar

# Try to use your image-based buttons (if available)
try:
    from pratigo.ui.image_button import ImageButton  # type: ignore
except Exception:
    ImageButton = None  # fallback

def _clamp(v: int, mn: int, mx: int) -> int:
    return max(mn, min(mx, v))


class QuestionsPage(QWidget):
    """Question flow widget with level selection, quiz, and results."""
    def __init__(
        self,
        db,
        module: str,
        on_back,
        on_progress_changed=None,
        audio=None,
        open_settings_callback=None,
        open_profile_callback=None,
        get_avatar_path=None,
        go_home_callback=None,
        parent=None,
    ):
        """Initialize the question flow for a given module."""
        super().__init__(parent)
        self.db = db
        self.module = module
        try:
            self.module_spec = get_module_spec(module)
        except KeyError:
            self.module_spec = None
        self.on_back = on_back
        self.on_progress_changed = on_progress_changed
        self.audio = audio
        self.open_settings_callback = open_settings_callback
        self.open_profile_callback = open_profile_callback
        self.get_avatar_path = get_avatar_path
        self.go_home_callback = go_home_callback

        # IMPORTANT: Theme (QSS) should own backgrounds
        self.setObjectName(f"QuestionsRoot_{self.module}")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        if self.db is None:
            raise ValueError("QuestionsPage requires a shared 'db' instance (got None).")
        if not self.module:
            raise ValueError("QuestionsPage requires a non-empty 'module'.")

        self.selected_level: int | None = None
        self.questions: list[dict] = []
        self.current_index: int = 0
        self.current_question: dict | None = None
        self.score: int = 0
        self._quiz_finished = False

        self._img_index_map: dict[int, int] = {}
        self._current_pixmap: QPixmap | None = None

        self._img_resize_pending: bool = False
        self._last_img_target_h: int | None = None
        self._last_img_target_w: int | None = None
        self._last_scaled_key: tuple[int, int] | None = None

        # keep topbars for avatar refresh
        self._topbars: list[TopBar] = []

        # level-select visuals
        self._levels_title_pm: QPixmap | None = None
        self._levels_mascot_pm: QPixmap | None = None
        self._levels_scaled_key: tuple[int, int] | None = None
        self._level_tile_size: tuple[int, int] = (180, 120)
        self._level_tile_img_by_level: dict[int, Path | None] = {}
        self._levels_grid: QGridLayout | None = None
        self._levels_grid_wrap: QWidget | None = None

        # quiz visuals
        self._quiz_left_mascot_pm: QPixmap | None = None
        self._quiz_left_scaled_key: tuple[int, int] | None = None

        # cached for dynamic sizing
        self._quiz_style_key: tuple[int, int] | None = None
        self._finish_style_key: tuple[int, int] | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 18)
        root.setSpacing(12)

        self.stack = QStackedLayout()
        root.addLayout(self.stack)

        self.level_select_page = self._build_level_select_page()
        self.quiz_page = self._build_quiz_page()
        self.finish_page = self._build_finish_page()

        self.stack.addWidget(self.level_select_page)
        self.stack.addWidget(self.quiz_page)
        self.stack.addWidget(self.finish_page)

        self.refresh_level_buttons()
        self.stack.setCurrentWidget(self.level_select_page)

    # -------------------------
    # SHADOW HELPERS
    # -------------------------
    def _apply_soft_shadow(self, widget: QWidget, blur: int = 22, y: int = 8, alpha: int = 65):
        """Apply a drop shadow to a widget if it has none."""
        try:
            if widget is None:
                return
            if widget.graphicsEffect() is not None:
                return
            eff = QGraphicsDropShadowEffect(widget)
            eff.setBlurRadius(int(blur))
            eff.setOffset(0, int(y))
            eff.setColor(QColor(0, 0, 0, int(alpha)))
            widget.setGraphicsEffect(eff)
        except Exception:
            pass

    # -------------------------
    # Audio
    # -------------------------
    def _play_click(self):
        """Play the click sound if enabled."""
        if self.audio:
            self.audio.play_click()

    def _play_correct(self):
        """Play the correct-answer sound if enabled."""
        if self.audio:
            self.audio.play_correct()

    def _play_fail(self):
        """Play the incorrect-answer sound if enabled."""
        if self.audio:
            self.audio.play_fail()

    def _play_success(self):
        """Play the pass sound if enabled."""
        if self.audio:
            self.audio.play_success()

    def _play_lose(self):
        """Play the fail sound if enabled."""
        if self.audio:
            self.audio.play_lose()

    # -------------------------
    def _module_title(self) -> str:
        """Return a display title for the current module."""
        if self.module_spec:
            return self.module_spec.display_name
        return self.module.replace("_", " ").title()

    def _safe(self, fn, *args, **kwargs):
        """Run a function safely and show UI fallback on errors."""
        try:
            return fn(*args, **kwargs)
        except Exception:
            tb = traceback.format_exc()
            print("\n=== ERROR (QuestionsPage) ===\n", tb)
            if hasattr(self, "question_label"):
                self.question_label.setText(
                    "Error: Internal error occurred.\n\n"
                    "Please check the terminal output (traceback) and send it."
                )
            if hasattr(self, "feedback_body"):
                self.feedback_body.setText("")
            if hasattr(self, "next_btn"):
                try:
                    self.next_btn.setEnabled(False)
                except Exception:
                    pass
            return None

    # -------------------------
    # TopBar actions
    # -------------------------
    def _open_settings(self):
        """Open the settings page via callback."""
        self._play_click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    def _open_profile(self):
        """Open the profile page via callback."""
        self._play_click()
        if callable(self.open_profile_callback):
            self.open_profile_callback()

    def _go_home(self):
        """Navigate home via callback."""
        self._play_click()
        if callable(self.go_home_callback):
            self.go_home_callback()

    def _get_avatar_path(self):
        """Return the avatar path from the callback."""
        if callable(self.get_avatar_path):
            return self.get_avatar_path()
        return None

    def _assets_dir(self) -> Path:
        """Return the shared assets directory."""
        return paths.assets_dir()

    def _get_logo_path(self):
        """Return the preferred logo path for the TopBar."""
        p = self._assets_dir() / "brand" / "app_icon.png"
        return p if p.exists() else None

    def refresh_topbars(self):
        """Refresh avatar images in any TopBars on this page."""
        for tb in self._topbars:
            try:
                tb.refresh_avatar()
            except Exception:
                pass

    def _make_topbar(self, title: str, on_back):
        """Create a TopBar and keep it for avatar refresh."""
        tb = TopBar(
            title=title,
            on_back=on_back,
            on_open_profile=self._open_profile,
            on_open_settings=self._open_settings,
            get_avatar_path=self._get_avatar_path,
            on_logo_clicked=self._go_home,
            get_logo_path=self._get_logo_path,
        )
        self._topbars.append(tb)
        return tb

    def _update_quiz_progress_ui(self):
        """Update the quiz progress label and bar."""
        total = max(1, len(self.questions))
        current = min(self.current_index + 1, total)
        self.quiz_progress_label.setText(f"Questions {current}/{total}")
        self.quiz_progress_bar.setValue(int((current / total) * 100))

    # -------------------------
    def _normalize_qtype(self, qtype: str) -> str:
        """Normalize question type strings to canonical keys."""
        qt = (qtype or "").strip().lower()
        if qt in ("multiple choice", "mcq", "multiple-choice", "multiplechoice"):
            return "mcq"
        if qt in ("fill_blank", "fill blank", "fill-in-the-blank", "fill in the blank"):
            return "fill_blank"
        if qt in ("word_bank_gap", "word bank gap", "wordbank_gap"):
            return "word_bank_gap"
        if qt in ("dialogue_mcq", "dialogue mcq"):
            return "dialogue_mcq"
        if qt in ("tf", "true/false", "true false", "true-false"):
            return "tf"
        return qt

    def _normalize_option_key(self, option_value: str | None) -> str:
        """Normalize MCQ correct-option values (a/1/option_a) to `option_*`."""
        raw = (option_value or "").strip().lower()
        if not raw:
            return ""

        if raw in {"a", "b", "c", "d"}:
            return f"option_{raw}"

        if raw in {"1", "2", "3", "4"}:
            return f"option_{chr(ord('a') + int(raw) - 1)}"

        if raw.startswith("option_"):
            suffix = raw.rsplit("_", 1)[-1]
            if suffix in {"a", "b", "c", "d"}:
                return f"option_{suffix}"
            if suffix in {"1", "2", "3", "4"}:
                return f"option_{chr(ord('a') + int(suffix) - 1)}"

        return ""

    def _normalize_answer_text(self, value: str | None) -> str:
        """Normalize answer text so quote variants/spacing do not break matching."""
        text = (value or "").strip().lower()
        if not text:
            return ""
        text = text.replace("“", '"').replace("”", '"').replace("’", "'")
        text = " ".join(text.split())
        if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
            text = text[1:-1].strip()
        return text

    def _resolve_mcq_correct(self) -> tuple[str, str]:
        """Resolve current MCQ correct option as (normalized_key, display_text)."""
        raw_correct = (
            self.current_question.get("correct_option")
            or self.current_question.get("correct_answer")
            or ""
        )
        correct_key = self._normalize_option_key(raw_correct)
        correct_text = ""
        normalized_raw = self._normalize_answer_text(raw_correct)

        for b in self.option_buttons:
            btn_key = self._normalize_option_key(b.property("opt_key"))
            btn_text = b.text() or ""

            if correct_key and btn_key == correct_key:
                correct_text = btn_text
                break

            if (not correct_key) and normalized_raw and self._normalize_answer_text(btn_text) == normalized_raw:
                correct_key = btn_key
                correct_text = btn_text
                break

        if not correct_text:
            correct_text = (raw_correct or "").strip()

        return correct_key, correct_text

    def _build_img_index_map_for_level(self, stable_questions: list[dict]):
        """Build a map of question id to image index for each type."""
        self._img_index_map = {}
        counters: dict[str, int] = {}
        for q in stable_questions:
            qid = q.get("id")
            if not isinstance(qid, int):
                continue
            t = self._normalize_qtype(q.get("question_type") or "")
            counters.setdefault(t, 0)
            idx = counters[t]
            counters[t] += 1
            self._img_index_map[qid] = idx

    # -------------------------
    # IMAGE
    # -------------------------
    def _update_question_image(self):
        """Resolve and display the image for the current question."""
        if self.selected_level is None or not self.current_question:
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
            self._last_scaled_key = None
            return

        qtype = self._normalize_qtype(self.current_question.get("question_type") or "")
        qid = self.current_question.get("id")

        idx_in_type = None
        if isinstance(qid, int):
            idx_in_type = self._img_index_map.get(qid)

        if idx_in_type is None:
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
            self._last_scaled_key = None
            return

        img_path = resolve_question_image_path(
            assets_dir=self._assets_dir(),
            module_key=self.module,
            level=int(self.selected_level),
            question_type=qtype,
            index_within_type=int(idx_in_type),
        )

        if not img_path:
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
            self._last_scaled_key = None
            return

        pix = QPixmap(str(img_path))
        if pix.isNull():
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
            self._last_scaled_key = None
            return

        self._current_pixmap = pix
        self._last_scaled_key = None
        self._update_image_frame_size()
        self._apply_scaled_pixmap()

    def _quiz_area_size(self) -> tuple[int, int]:
        """Return the effective quiz content area size for responsive calculations."""
        if hasattr(self, "quiz_main"):
            qw = int(self.quiz_main.width())
            qh = int(self.quiz_main.height())
            if qw > 10 and qh > 10:
                return qw, qh
        return max(1, self.width()), max(1, self.height())

    def _quiz_ui_scale(self) -> float:
        """Return a responsive UI scale factor from quiz content area."""
        w, h = self._quiz_area_size()
        # Baseline tuned for quiz content area (not full window size).
        base = min(w / 1200.0, h / 620.0)
        return max(0.78, min(1.55, base))

    def _calc_target_image_height(self) -> int:
        """Calculate target image height based on window size."""
        # Use quiz content height (not full page) so small windows do not over-grow image.
        _, h = self._quiz_area_size()
        scale = self._quiz_ui_scale()
        target = int(h * 0.34 * scale)
        return _clamp(target, 150, 620)

    def _calc_target_image_width(self) -> int:
        """Calculate target image width based on window size."""
        w, _ = self._quiz_area_size()
        scale = self._quiz_ui_scale()
        target = int(w * 0.24 * scale)
        return _clamp(target, 190, 620)

    def _update_image_frame_size(self):
        """Update the fixed image container size."""
        target_h = self._calc_target_image_height()
        target_w = self._calc_target_image_width()

        if self._last_img_target_h == target_h and self._last_img_target_w == target_w:
            return

        self._last_img_target_h = target_h
        self._last_img_target_w = target_w

        # fixed box to scale pixmap consistently and keep centered
        self.question_image.setFixedSize(target_w, target_h)

    def _apply_scaled_pixmap(self):
        """Scale and apply the current pixmap to the image label."""
        if not self._current_pixmap or self._current_pixmap.isNull():
            return

        w = max(220, self.question_image.width())
        h = max(170, self.question_image.height())

        key = (w, h)
        if self._last_scaled_key == key:
            return
        self._last_scaled_key = key

        scaled = self._current_pixmap.scaled(
            w,
            h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.question_image.setPixmap(scaled)
        self.question_image.show()

    # -------------------------
    # QUIZ LEFT MASCOT (BIGGER)
    # -------------------------
    def _quiz_left_mascot_path(self) -> Path | None:
        """Return the quiz mascot image path."""
        p = self._assets_dir() / "mascot_skins" / "level_screen_questions_skin.png"
        return p if p.exists() else None

    def _apply_quiz_left_mascot(self):
        """Load the quiz mascot pixmap and apply initial scaling."""
        mp = self._quiz_left_mascot_path()
        self._quiz_left_mascot_pm = QPixmap(str(mp)) if mp else QPixmap()
        self._quiz_left_scaled_key = None
        self._apply_quiz_left_scaling()

    def _apply_quiz_left_scaling(self):
        """Scale the quiz mascot to fit the current window size."""
        if not hasattr(self, "quiz_left_mascot"):
            return

        w, h = self._quiz_area_size()
        key = (w, h)
        if self._quiz_left_scaled_key == key:
            return
        self._quiz_left_scaled_key = key

        if self._quiz_left_mascot_pm and not self._quiz_left_mascot_pm.isNull():
            # Keep mascot scaling in sync with the question image.
            img_h = self._calc_target_image_height()
            img_w = self._calc_target_image_width()
            max_h = _clamp(int(img_h * 0.96), 140, 620)
            max_w = _clamp(int(img_w * 0.96), 140, 620)
            scaled = self._quiz_left_mascot_pm.scaled(
                max_w,
                max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.quiz_left_mascot.setPixmap(scaled)
            self.quiz_left_mascot.setVisible(True)
        else:
            self.quiz_left_mascot.clear()
            self.quiz_left_mascot.setVisible(False)

    # -------------------------
    # LEVELS (same as before)
    # -------------------------
    def _levels_dir(self) -> Path:
        """Return the base levels screen directory."""
        return self._assets_dir() / "levels_screen"

    def _resolve_level_tile_path(self, level: int, is_available: bool) -> Path | None:
        """Return the image path for a level tile."""
        suffix = "available" if is_available else "locked"
        folder = self._levels_dir() / suffix
        name = f"level_{level}_{suffix}.png"
        p = folder / name
        return p if p.exists() else None

    def _questions_title_path(self) -> Path | None:
        """Return the questions title image for the current module."""
        if not self.module_spec:
            return None
        p = self._levels_dir() / self.module_spec.questions_text_image
        return p if p.exists() else None

    def _questions_mascot_path(self) -> Path | None:
        """Return the mascot image shown on the level select screen."""
        p = self._assets_dir() / "mascot_skins" / "level_screen_questions_skin.png"
        return p if p.exists() else None

    def _apply_levels_header_images(self):
        """Load and apply header images for the levels screen."""
        tp = self._questions_title_path()
        self._levels_title_pm = QPixmap(str(tp)) if tp else QPixmap()
        if self._levels_title_pm.isNull():
            self.levels_title_label.setText(f"{self._module_title().upper()}-QUESTIONS")
        else:
            self.levels_title_label.setText("")
            self.levels_title_label.setPixmap(self._levels_title_pm)

        mp = self._questions_mascot_path()
        self._levels_mascot_pm = QPixmap(str(mp)) if mp else QPixmap()
        if self._levels_mascot_pm.isNull():
            self.levels_mascot_label.clear()
        else:
            self.levels_mascot_label.setPixmap(self._levels_mascot_pm)

        self._levels_scaled_key = None
        self._apply_levels_scaling()

    def _apply_levels_scaling(self):
        """Scale header images on the levels screen."""
        w = max(1, self.width())
        h = max(1, self.height())
        key = (w, h)
        if self._levels_scaled_key == key:
            return
        self._levels_scaled_key = key

        if self._levels_title_pm and not self._levels_title_pm.isNull():
            max_w = int(w * 0.72)
            max_h = int(h * 0.26)
            scaled = self._levels_title_pm.scaled(
                max_w,
                max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.levels_title_label.setPixmap(scaled)

        if self._levels_mascot_pm and not self._levels_mascot_pm.isNull():
            max_w = int(w * 0.34)
            max_h = int(h * 0.60)
            scaled = self._levels_mascot_pm.scaled(
                max_w,
                max_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.levels_mascot_label.setPixmap(scaled)

        base = min(w, h)
        tile_w = _clamp(int(base * 0.20), 100, 280)
        tile_h = _clamp(int(tile_w * 0.70), 70, 180)
        gap = _clamp(int(tile_w * 0.12), 10, 24)
        if self._level_tile_size != (tile_w, tile_h):
            self._level_tile_size = (tile_w, tile_h)
            for lvl, btn in self._level_btn_by_level.items():
                img_path = self._level_tile_img_by_level.get(lvl)
                self._set_tile_icon(btn, img_path, tile_w, tile_h)

        if self._levels_grid:
            self._levels_grid.setHorizontalSpacing(gap)
            self._levels_grid.setVerticalSpacing(gap)

    def _make_level_tile_button(self) -> QPushButton:
        """Create a level tile button with shared styles."""
        b = QPushButton()
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.setFlat(True)
        b.setStyleSheet("QPushButton { border: none; background: transparent; padding: 0px; }")
        b.setIconSize(QPixmap(10, 10).size())
        return b

    def _set_tile_icon(self, btn: QPushButton, img_path: Path | None, tile_w: int, tile_h: int):
        """Apply the tile icon image to a button."""
        tile_w = int(tile_w)
        tile_h = int(tile_h)

        btn.setFixedSize(tile_w, tile_h)

        if not img_path or not img_path.exists():
            btn.setIcon(QIcon())
            btn.setText("")
            return

        pm = QPixmap(str(img_path))
        if pm.isNull():
            btn.setIcon(QIcon())
            btn.setText("")
            return

        scale = 0.85
        target_w = int(tile_w * scale)
        target_h = int(tile_h * scale)

        pm2 = pm.scaled(
            target_w,
            target_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        canvas = QPixmap(tile_w, tile_h)
        canvas.fill(Qt.GlobalColor.transparent)

        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        x = (tile_w - pm2.width()) // 2
        y = (tile_h - pm2.height()) // 2
        painter.drawPixmap(x, y, pm2)
        painter.end()

        btn.setText("")
        btn.setIcon(QIcon(canvas))
        btn.setIconSize(canvas.size())

    # =========================================================
    # PAGE 1: LEVEL SELECT
    # =========================================================
    def _build_level_select_page(self) -> QWidget:
        """Build the level selection page."""
        page = QWidget()
        page.setObjectName(f"QuestionsRoot_{self.module}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        tb = self._make_topbar("", on_back=self.on_back)
        layout.addWidget(tb)

        self.levels_title_label = QLabel()
        self.levels_title_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(self.levels_title_label, 0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(28)

        left = QWidget()
        left.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        left.setStyleSheet("background: transparent;")
        self._levels_grid_wrap = left

        left_layout = QGridLayout(left)
        self._levels_grid = left_layout
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setHorizontalSpacing(22)
        left_layout.setVerticalSpacing(22)
        left_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        positions = {
            1: (0, 0),
            2: (0, 1),
            3: (0, 2),
            4: (1, 0),
            5: (1, 1),
            6: (1, 2),
            7: (2, 0),
            8: (2, 1),
            9: (2, 2),
            10: (2, 3),
        }

        self.level_buttons = []
        self._level_btn_by_level = {}

        for lvl in range(1, MAX_LEVELS + 1):
            btn = self._make_level_tile_button()
            btn.clicked.connect(lambda _, x=lvl: (self._play_click(), self._safe(self.start_level, x)))
            self.level_buttons.append(btn)
            self._level_btn_by_level[lvl] = btn

            r, c = positions[lvl]
            left_layout.addWidget(btn, r, c, Qt.AlignmentFlag.AlignCenter)

        body.addWidget(left, 3, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        self.levels_mascot_label = QLabel()
        self.levels_mascot_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.levels_mascot_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        body.addWidget(self.levels_mascot_label, 1)

        layout.addLayout(body, 1)

        self._apply_levels_header_images()
        return page

    def refresh_level_buttons(self):
        """Refresh level button availability and icons."""
        unlocked = set(self.db.get_unlocked_levels(self.module))
        if not unlocked:
            unlocked = {1}

        for lvl in range(1, MAX_LEVELS + 1):
            btn = self._level_btn_by_level.get(lvl)
            if btn is None:
                continue

            has_questions = bool(self.db.get_questions_for_level(self.module, lvl))
            is_available = (lvl in unlocked) and has_questions

            img_path = self._resolve_level_tile_path(lvl, is_available=is_available)
            self._level_tile_img_by_level[lvl] = img_path
            self._set_tile_icon(btn, img_path, *self._level_tile_size)

            btn.setEnabled(bool(is_available))
            btn.setCursor(Qt.CursorShape.PointingHandCursor if is_available else Qt.CursorShape.ArrowCursor)

        self._levels_scaled_key = None
        self._apply_levels_scaling()

    # =========================================================
    # QUIZ STYLES (dynamic scaling)
    # =========================================================
    def _pill_btn_base_style(self, font_px: int, pad_y: int, pad_x: int, radius: int) -> str:
        """Return the base CSS for quiz pill buttons."""
        return f"""
            QPushButton {{
                border: none;
                background: rgba(255,255,255,0.92);
                padding: {pad_y}px {pad_x}px;
                border-radius: {radius}px;
                font-size: {font_px}px;
                font-weight: 800;
            }}
            QPushButton:hover {{ background: rgba(255,255,255,0.98); }}
            QPushButton:disabled {{ background: rgba(255,255,255,0.70); }}
        """

    def _pill_btn_wrong_style(self, font_px: int, pad_y: int, pad_x: int, radius: int) -> str:
        """Return the CSS for a wrong-answer pill button."""
        return f"""
            QPushButton {{
                border: none;
                background: #B35A55;
                color: #111;
                padding: {pad_y}px {pad_x}px;
                border-radius: {radius}px;
                font-size: {font_px}px;
                font-weight: 900;
            }}
        """

    def _pill_btn_correct_style(self, font_px: int, pad_y: int, pad_x: int, radius: int) -> str:
        """Return the CSS for a correct-answer pill button."""
        return f"""
            QPushButton {{
                border: none;
                background: #7BCB8C;
                color: #111;
                padding: {pad_y}px {pad_x}px;
                border-radius: {radius}px;
                font-size: {font_px}px;
                font-weight: 900;
            }}
        """

    def _build_feedback_card(self) -> QWidget:
        """Create the feedback card widget used during quizzes."""
        card = QFrame()
        card.setObjectName("AnswerFeedbackCard")
        card.setFrameShape(QFrame.Shape.NoFrame)
        card.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Maximum)

        card.setStyleSheet("""
            QFrame#AnswerFeedbackCard {
                background: #CFEFE6;
                border-radius: 18px;
                padding: 0px;
            }
        """)
        self._apply_soft_shadow(card, blur=28, y=10, alpha=55)

        # Keep layout slot ALWAYS (prevent image shift). We toggle opacity.
        self._fb_opacity = QGraphicsOpacityEffect(card)
        self._fb_opacity.setOpacity(0.0)
        card.setGraphicsEffect(self._fb_opacity)  # Qt allows one effect only (opacity replaces shadow)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        # IMPORTANT: force transparent label backgrounds
        self.feedback_title = QLabel("WRONG")
        self.feedback_title.setStyleSheet("background: transparent; font-weight: 900;")
        lay.addWidget(self.feedback_title)

        self.feedback_correct_line = QLabel("")
        self.feedback_correct_line.setWordWrap(True)
        self.feedback_correct_line.setStyleSheet("background: transparent; font-weight: 900;")
        lay.addWidget(self.feedback_correct_line)

        self.feedback_body = QLabel("")
        self.feedback_body.setWordWrap(True)
        self.feedback_body.setStyleSheet("background: transparent; font-weight: 700;")
        lay.addWidget(self.feedback_body)

        # Start hidden (opacity 0)
        card.setEnabled(False)
        return card

    def _set_feedback_card(self, ok: bool, correct_text: str, explanation: str):
        """Populate and show the feedback card."""
        if ok:
            self.feedback_panel.setStyleSheet("""
                QFrame#AnswerFeedbackCard {
                    background: #DFF5E3;
                    border-radius: 18px;
                }
            """)
            self.feedback_title.setText("CORRECT")
            self.feedback_correct_line.setText("")
            self.feedback_body.setText(explanation or "")
        else:
            self.feedback_panel.setStyleSheet("""
                QFrame#AnswerFeedbackCard {
                    background: #CFEFE6;
                    border-radius: 18px;
                }
            """)
            self.feedback_title.setText("WRONG")
            self.feedback_correct_line.setText(f"Correct answer: {correct_text}")
            self.feedback_body.setText(explanation or "")

        # show without changing layout geometry
        self.feedback_panel.setEnabled(True)
        if hasattr(self, "_fb_opacity") and self._fb_opacity:
            self._fb_opacity.setOpacity(1.0)

    def _hide_feedback_card(self):
        """Hide and clear the feedback card without layout shifts."""
        if hasattr(self, "feedback_panel"):
            self.feedback_title.setText("")
            self.feedback_correct_line.setText("")
            self.feedback_body.setText("")
            self.feedback_panel.setEnabled(False)
            if hasattr(self, "_fb_opacity") and self._fb_opacity:
                self._fb_opacity.setOpacity(0.0)

    def _apply_quiz_scaling(self):
        """Apply responsive scaling for the quiz page."""
        if not hasattr(self, "quiz_main"):
            return
        w, h = self._quiz_area_size()
        key = (w, h)
        if self._quiz_style_key == key:
            return
        self._quiz_style_key = key
        scale = self._quiz_ui_scale()

        # fonts (slightly more aggressive downscale on small screens to keep full questions visible)
        title_px = _clamp(int(h * 0.024 * scale), 13, 26)
        q_px = _clamp(int(h * 0.026 * scale), 12, 32)
        opt_px = _clamp(int(h * 0.020 * scale), 11, 24)
        small_px = _clamp(int(h * 0.017 * scale), 10, 18)

        # sizes
        btn_h = _clamp(int(h * 0.060 * scale), 32, 70)
        next_h = _clamp(int(h * 0.074 * scale), 42, 74)

        pad_y = _clamp(int(btn_h * 0.22), 8, 12)
        pad_x = _clamp(int(w * 0.015), 12, 18)
        radius = _clamp(int(btn_h * 0.45), 14, 24)

        # feedback width (always reserved to keep image centered)
        fb_w = _clamp(int(w * 0.24), 260, 380)
        self.feedback_panel.setFixedWidth(fb_w)
        # Keep left and right columns symmetric so mascot is not pinned to far-left.
        self.quiz_left_mascot.setFixedWidth(fb_w)

        # image frame
        self._update_image_frame_size()

        # title pill
        self.quiz_title_pill.setStyleSheet(f"""
            QLabel {{
                background: rgba(255,255,255,0.92);
                border-radius: 16px;
                padding: 8px 14px;
                font-size: {title_px}px;
                font-weight: 900;
            }}
        """)

        # progress label
        self.quiz_progress_label.setStyleSheet(f"font-size: {small_px}px; font-weight: 900;")

        # question label (allow wrapping + expanding)
        self.question_label.setStyleSheet(f"font-size: {q_px}px; font-weight: 900;")
        self.question_label.setMaximumWidth(_clamp(int(w * 0.82), 520, 1300))
        if h >= 680:
            # Avoid excessive empty vertical block on large screens.
            self.question_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        else:
            self.question_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # option styles (base)
        base_css = self._pill_btn_base_style(opt_px, pad_y, pad_x, radius)
        self._css_base = base_css
        self._css_wrong = self._pill_btn_wrong_style(opt_px, pad_y, pad_x, radius)
        self._css_correct = self._pill_btn_correct_style(opt_px, pad_y, pad_x, radius)

        for b in self.option_buttons:
            b.setMinimumHeight(btn_h)
            if b.isEnabled():
                b.setStyleSheet(base_css)

        self.true_btn.setMinimumHeight(btn_h)
        self.false_btn.setMinimumHeight(btn_h)
        if self.true_btn.isEnabled():
            self.true_btn.setStyleSheet(base_css)
        if self.false_btn.isEnabled():
            self.false_btn.setStyleSheet(base_css)

        self.fill_input.setMinimumHeight(_clamp(int(btn_h * 0.85), 30, 46))
        self.fill_submit.setMinimumHeight(btn_h)
        if self.fill_submit.isEnabled():
            self.fill_submit.setStyleSheet(base_css)

        for b in self.bank_buttons:
            b.setMinimumHeight(btn_h)
            if b.isEnabled():
                b.setStyleSheet(base_css)

        # NEXT button: works for both QPushButton and ImageButton
        if hasattr(self.next_btn, "setMinimumHeight"):
            try:
                self.next_btn.setMinimumHeight(next_h)
            except Exception:
                pass

        # NEXT button (fallback QPushButton styling)
        if isinstance(self.next_btn, QPushButton):
            self.next_btn.setStyleSheet(f"""
                QPushButton {{
                    border: none;
                    background: #8ED8A2;
                    border-radius: {_clamp(int(next_h * 0.42), 18, 26)}px;
                    padding: 12px 18px;
                    font-size: {_clamp(int(h * 0.022), 13, 20)}px;
                    font-weight: 900;
                }}
                QPushButton:disabled {{
                    background: rgba(255,255,255,0.60);
                }}
            """)

        # feedback texts
        self.feedback_title.setStyleSheet(
            f"background: transparent; font-size: {_clamp(int(h*0.022), 13, 20)}px; font-weight: 900;"
        )
        self.feedback_correct_line.setStyleSheet(
            f"background: transparent; font-size: {_clamp(int(h*0.018), 11, 16)}px; font-weight: 900;"
        )
        self.feedback_body.setStyleSheet(
            f"background: transparent; font-size: {_clamp(int(h*0.017), 10, 15)}px; font-weight: 700;"
        )

        # recalc mascot
        self._apply_quiz_left_scaling()

        # re-apply pixmap scaling
        if self.question_image.isVisible():
            self._apply_scaled_pixmap()

    # =========================================================
    # PAGE 2: QUIZ (NO SCROLL, stable-centered image)
    # =========================================================
    def _guess_next_button_path(self) -> Path | None:
        """Try to find a suitable image for the NEXT button."""
        folder = self._assets_dir() / "questions_page"
        candidates = [
            folder / "questions_next_button.png",
            folder / "next_button.png",
            folder / "questions_next.png",
        ]
        for p in candidates:
            if p.exists():
                return p
        return None

    def _make_next_button_widget(self) -> QWidget:
        """Create the NEXT button, using an image button if available."""
        p = self._guess_next_button_path()
        if ImageButton is not None and p is not None and p.exists():
            btn = ImageButton(str(p))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setEnabled(False)
            btn.clicked.connect(lambda: (self._play_click(), self._safe(self.next_question)))
            return btn

        # fallback
        btn2 = QPushButton("NEXT")
        btn2.setEnabled(False)
        btn2.setCursor(Qt.CursorShape.PointingHandCursor)
        self._apply_soft_shadow(btn2, blur=24, y=9, alpha=55)
        btn2.clicked.connect(lambda: (self._play_click(), self._safe(self.next_question)))
        return btn2

    def _build_quiz_page(self) -> QWidget:
        """Build the main quiz page layout."""
        page = QWidget()
        page.setObjectName(f"QuestionsRoot_{self.module}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        tb = self._make_topbar("", on_back=self.back_to_levels)
        layout.addWidget(tb)

        self.quiz_title_pill = QLabel(f"{self._module_title()} - Level 1 Questions")
        self.quiz_title_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.quiz_title_pill.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        layout.addWidget(self.quiz_title_pill, 0, Qt.AlignmentFlag.AlignHCenter)

        prog_row = QHBoxLayout()
        prog_row.setContentsMargins(0, 0, 0, 0)
        prog_row.setSpacing(12)

        self.quiz_progress_label = QLabel("Questions 0/0")
        prog_row.addWidget(self.quiz_progress_label, 0, Qt.AlignmentFlag.AlignLeft)

        self.quiz_progress_bar = QProgressBar()
        self.quiz_progress_bar.setRange(0, 100)
        self.quiz_progress_bar.setValue(0)
        self.quiz_progress_bar.setTextVisible(False)
        self.quiz_progress_bar.setFixedHeight(14)
        self.quiz_progress_bar.setStyleSheet("""
            QProgressBar { background: rgba(255,255,255,0.75); border-radius: 7px; }
            QProgressBar::chunk { background: #E56B4A; border-radius: 7px; }
        """)
        prog_row.addWidget(self.quiz_progress_bar, 1)
        layout.addLayout(prog_row)

        # MAIN CONTENT (no scroll)
        self.quiz_main = QWidget()
        self.quiz_main.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.quiz_main.setStyleSheet("background: transparent;")
        self.quiz_main.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        main = QVBoxLayout(self.quiz_main)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(14)

        # TOP ROW: Mascot | spacer | Image | spacer | Feedback (slot always reserved)
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(16)

        self.quiz_left_mascot = QLabel()
        self.quiz_left_mascot.setAlignment(Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignTop)
        self.quiz_left_mascot.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        top_row.addWidget(self.quiz_left_mascot, 1, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        self.question_image = QLabel()
        self.question_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.question_image.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.question_image.setMinimumSize(220, 170)
        self.question_image.hide()
        top_row.addWidget(self.question_image, 1, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        self.feedback_panel = self._build_feedback_card()
        top_row.addWidget(self.feedback_panel, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)

        main.addLayout(top_row)

        self.question_label = QLabel("")
        self.question_label.setWordWrap(True)
        self.question_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        # Let question text take remaining space so long prompts stay fully visible.
        self.question_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main.addWidget(self.question_label, 1, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)

        # OPTIONS GRID
        self.options_grid = QGridLayout()
        self.options_grid.setContentsMargins(0, 0, 0, 0)
        self.options_grid.setHorizontalSpacing(18)
        self.options_grid.setVerticalSpacing(12)

        self.option_buttons: list[QPushButton] = []
        for i in range(4):
            btn = QPushButton("")
            btn.setVisible(False)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._apply_soft_shadow(btn, blur=18, y=7, alpha=45)
            btn.clicked.connect(lambda _, b=btn: self._safe(self.handle_option_click, b))
            self.option_buttons.append(btn)

            r, c = (0, i) if i < 2 else (1, i - 2)
            self.options_grid.addWidget(btn, r, c)

        main.addLayout(self.options_grid)

        # TF
        self.tf_layout = QHBoxLayout()
        self.tf_layout.setSpacing(18)
        self.true_btn = QPushButton("True")
        self.false_btn = QPushButton("False")
        for b in (self.true_btn, self.false_btn):
            b.setVisible(False)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._apply_soft_shadow(b, blur=18, y=7, alpha=45)
        self.true_btn.clicked.connect(lambda: self._safe(self.handle_tf_click, "T"))
        self.false_btn.clicked.connect(lambda: self._safe(self.handle_tf_click, "F"))
        self.tf_layout.addWidget(self.true_btn)
        self.tf_layout.addWidget(self.false_btn)
        main.addLayout(self.tf_layout)

        # Fill blank
        self.fill_input = QLineEdit()
        self.fill_input.setPlaceholderText("Type the missing word.")
        self.fill_input.setVisible(False)

        self.fill_submit = QPushButton("Submit")
        self.fill_submit.setVisible(False)
        self._apply_soft_shadow(self.fill_submit, blur=20, y=8, alpha=50)
        self.fill_submit.clicked.connect(lambda: (self._play_click(), self._safe(self.handle_fill_submit)))

        main.addWidget(self.fill_input)
        main.addWidget(self.fill_submit, 0, Qt.AlignmentFlag.AlignLeft)

        # Word bank
        self.bank_grid = QGridLayout()
        self.bank_grid.setContentsMargins(0, 0, 0, 0)
        self.bank_grid.setHorizontalSpacing(12)
        self.bank_grid.setVerticalSpacing(12)
        self.bank_buttons: list[QPushButton] = []
        for i in range(6):
            b = QPushButton("")
            b.setVisible(False)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._apply_soft_shadow(b, blur=18, y=7, alpha=45)
            b.clicked.connect(lambda _, bb=b: self._safe(self.handle_bank_click, bb))
            self.bank_buttons.append(b)
            self.bank_grid.addWidget(b, i // 3, i % 3)
        main.addLayout(self.bank_grid)

        layout.addWidget(self.quiz_main, 1)

        # Bottom NEXT
        bottom = QHBoxLayout()
        bottom.addStretch()

        self.next_btn = self._make_next_button_widget()
        bottom.addWidget(self.next_btn)

        layout.addLayout(bottom)

        self._apply_quiz_left_mascot()

        # initial scaling
        self._apply_quiz_scaling()
        return page

    # =========================================================
    # PAGE 3: FINISH (improved)
    # =========================================================
    def _finish_btn_style(self, bg: str, font_px: int) -> str:
        """Return the CSS string for finish screen buttons."""
        return f"""
            QPushButton {{
                border: none;
                background: {bg};
                border-radius: 18px;
                padding: 12px 16px;
                font-size: {font_px}px;
                font-weight: 900;
            }}
            QPushButton:disabled {{ background: rgba(255,255,255,0.60); }}
        """

    def _build_finish_page(self) -> QWidget:
        """Build the finish/results page."""
        page = QWidget()
        page.setObjectName(f"QuestionsRoot_{self.module}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        tb = self._make_topbar(f"{self._module_title()} - Result", on_back=self.back_to_levels)
        layout.addWidget(tb)

        self.finish_card = QFrame()
        self.finish_card.setObjectName("FinishCard")
        self.finish_card.setStyleSheet("""
            QFrame#FinishCard {
                background: rgba(255,255,255,0.85);
                border-radius: 22px;
            }
        """)
        self._apply_soft_shadow(self.finish_card, blur=34, y=12, alpha=55)

        c = QVBoxLayout(self.finish_card)
        c.setContentsMargins(28, 26, 28, 26)
        c.setSpacing(12)

        self.finish_title = QLabel("Finished")
        self.finish_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_title.setStyleSheet("background: transparent; font-size: 24px; font-weight: 900;")
        c.addWidget(self.finish_title)

        self.finish_score = QLabel("Score: 0 / 0")
        self.finish_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_score.setStyleSheet("background: transparent; font-size: 18px; font-weight: 900;")
        c.addWidget(self.finish_score)

        self.finish_percent = QLabel("Success: 0%")
        self.finish_percent.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_percent.setStyleSheet("background: transparent; font-size: 16px; font-weight: 900;")
        c.addWidget(self.finish_percent)

        self.finish_bar = QProgressBar()
        self.finish_bar.setRange(0, 100)
        self.finish_bar.setValue(0)
        self.finish_bar.setTextVisible(False)
        self.finish_bar.setFixedHeight(18)
        self.finish_bar.setStyleSheet("""
            QProgressBar { background: rgba(255,255,255,0.70); border-radius: 9px; }
            QProgressBar::chunk { background: #E56B4A; border-radius: 9px; }
        """)
        c.addWidget(self.finish_bar)

        layout.addWidget(self.finish_card, 0, Qt.AlignmentFlag.AlignHCenter)

        # Buttons
        row = QHBoxLayout()
        row.setSpacing(14)

        self.retry_btn = QPushButton("Retry")
        self.back_finish_btn = QPushButton("Back to Levels")
        self.next_level_btn = QPushButton("Next Level")

        for b in (self.retry_btn, self.back_finish_btn, self.next_level_btn):
            b.setMinimumHeight(52)
            self._apply_soft_shadow(b, blur=22, y=8, alpha=55)

        self.retry_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.retry_level)))
        self.back_finish_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.back_to_levels)))
        self.next_level_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.start_next_level)))

        self.retry_btn.setStyleSheet(self._finish_btn_style("#F6D46B", 16))
        self.back_finish_btn.setStyleSheet(self._finish_btn_style("rgba(255,255,255,0.92)", 16))
        self.next_level_btn.setStyleSheet(self._finish_btn_style("#8ED8A2", 16))
        self.next_level_btn.setEnabled(False)
        self.next_level_btn.setVisible(False)  # IMPORTANT: hidden unless passed

        row.addWidget(self.retry_btn)
        row.addWidget(self.back_finish_btn)
        row.addWidget(self.next_level_btn)

        layout.addLayout(row)
        layout.addStretch(1)
        return page

    def _apply_finish_scaling(self):
        """Scale finish screen elements to window size."""
        w = max(1, self.width())
        h = max(1, self.height())
        key = (w, h)
        if self._finish_style_key == key:
            return
        self._finish_style_key = key

        card_w = _clamp(int(w * 0.60), 520, 860)
        self.finish_card.setFixedWidth(card_w)

        title_px = _clamp(int(h * 0.040), 22, 38)
        score_px = _clamp(int(h * 0.026), 16, 24)
        pct_px = _clamp(int(h * 0.022), 14, 20)

        self.finish_title.setStyleSheet(f"background: transparent; font-size: {title_px}px; font-weight: 900;")
        self.finish_score.setStyleSheet(f"background: transparent; font-size: {score_px}px; font-weight: 900;")
        self.finish_percent.setStyleSheet(f"background: transparent; font-size: {pct_px}px; font-weight: 900;")

    # =========================================================
    # FLOW
    # =========================================================
    def start_level(self, level: int):
        """Load questions for a level and start the quiz."""
        self.selected_level = level
        self._quiz_finished = False
        if hasattr(self, "quiz_title_pill"):
            self.quiz_title_pill.setText(f"{self._module_title()} - Level {level} Questions")

        stable_q = self.db.get_questions_for_level(self.module, level)
        if not stable_q:
            QMessageBox.warning(self, "No Data", f"No questions found for Level {level}.")
            return

        self._build_img_index_map_for_level(stable_q)
        random.shuffle(stable_q)

        self.questions = stable_q
        self.current_index = 0
        self.score = 0

        self.stack.setCurrentWidget(self.quiz_page)
        self._update_quiz_progress_ui()
        self.show_question()

        self._apply_quiz_scaling()

    def _reset_option_styles(self):
        """Reset option button styles to the base state."""
        base = getattr(self, "_css_base", self._pill_btn_base_style(16, 12, 16, 18))

        for b in getattr(self, "option_buttons", []):
            b.setStyleSheet(base)

        if hasattr(self, "true_btn"):
            self.true_btn.setStyleSheet(base)
        if hasattr(self, "false_btn"):
            self.false_btn.setStyleSheet(base)

        for b in getattr(self, "bank_buttons", []):
            b.setStyleSheet(base)

        if hasattr(self, "fill_submit"):
            self.fill_submit.setStyleSheet(base)

    def hide_all_inputs(self):
        """Hide and reset all input widgets before rendering a question."""
        for b in self.option_buttons:
            b.setVisible(False)
            b.setEnabled(True)
            b.setText("")
            b.setProperty("opt_key", None)

        self.true_btn.setVisible(False)
        self.false_btn.setVisible(False)
        self.true_btn.setEnabled(True)
        self.false_btn.setEnabled(True)

        self.fill_input.setVisible(False)
        self.fill_submit.setVisible(False)
        self.fill_input.setEnabled(True)
        self.fill_submit.setEnabled(True)
        self.fill_input.clear()

        for b in self.bank_buttons:
            b.setVisible(False)
            b.setEnabled(True)
            b.setText("")

        self._reset_option_styles()

    def _set_next_enabled(self, enabled: bool):
        """Enable or disable the NEXT button safely."""
        # Supports both QPushButton and ImageButton
        try:
            self.next_btn.setEnabled(bool(enabled))
        except Exception:
            pass

    def show_question(self):
        """Render the current question and its inputs."""
        self._set_next_enabled(False)
        self.hide_all_inputs()
        self._hide_feedback_card()

        if self.current_index >= len(self.questions):
            self.finish_quiz()
            return

        self._update_quiz_progress_ui()
        self.current_question = self.questions[self.current_index]
        qtype = self._normalize_qtype(self.current_question.get("question_type") or "")

        self._update_question_image()
        self._apply_quiz_scaling()

        if qtype == "tf":
            statement = self.current_question.get("statement") or ""
            self.question_label.setText(statement)
            self.true_btn.setVisible(True)
            self.false_btn.setVisible(True)
            self._apply_quiz_scaling()
            return

        if qtype == "fill_blank":
            sent = self.current_question.get("sentence_with_gap") or ""
            self.question_label.setText(sent)
            self.fill_input.setVisible(True)
            self.fill_submit.setVisible(True)
            self.fill_input.setFocus()
            self._apply_quiz_scaling()
            return

        if qtype == "word_bank_gap":
            sent = self.current_question.get("sentence_with_gap") or ""
            self.question_label.setText(sent)
            raw = self.current_question.get("option_1to6") or ""
            words = [w.strip() for w in raw.split(",") if w.strip()]
            while len(words) < 6:
                words.append("")
            for i in range(6):
                self.bank_buttons[i].setText(words[i])
                self.bank_buttons[i].setVisible(True)
            self._apply_quiz_scaling()
            return

        if qtype == "dialogue_mcq":
            dialogue = self.current_question.get("dialogue") or ""
            q = self.current_question.get("question") or ""
            self.question_label.setText(f"{dialogue}\n\n{q}")
            self._show_mcq_options()
            self._apply_quiz_scaling()
            return

        if qtype == "mcq":
            q = self.current_question.get("question") or ""
            self.question_label.setText(q)
            self._show_mcq_options()
            self._apply_quiz_scaling()
            return

        self.question_label.setText("Unsupported question type. Click Next to continue.")
        self._set_next_enabled(True)
        self._apply_quiz_scaling()

    def _show_mcq_options(self):
        """Display MCQ option buttons with current options."""
        options = [
            ("option_a", self.current_question.get("option_a") or ""),
            ("option_b", self.current_question.get("option_b") or ""),
            ("option_c", self.current_question.get("option_c") or ""),
            ("option_d", self.current_question.get("option_d") or ""),
        ]
        for i, (key, text) in enumerate(options):
            btn = self.option_buttons[i]
            btn.setProperty("opt_key", key)
            btn.setText(text)
            btn.setVisible(True)
            btn.setEnabled(True)

        self._reset_option_styles()

    def _after_answer(self):
        """Handle common logic after an answer is submitted."""
        is_last = (self.current_index == len(self.questions) - 1)
        if is_last:
            QTimer.singleShot(300, lambda: self._safe(self.finish_quiz))
        else:
            self._set_next_enabled(True)

    def handle_option_click(self, btn: QPushButton):
        """Handle a multiple-choice option click."""
        chosen_key = self._normalize_option_key(btn.property("opt_key"))
        correct_key, correct_text = self._resolve_mcq_correct()
        explanation = self.current_question.get("explanation") or ""

        for b in self.option_buttons:
            b.setEnabled(False)

        is_correct = False
        if correct_key:
            is_correct = (chosen_key == correct_key)
        else:
            is_correct = (
                self._normalize_answer_text(btn.text())
                == self._normalize_answer_text(correct_text)
            )

        if is_correct:
            self.score += 1
            self._play_correct()
            btn.setStyleSheet(self._css_correct)
            self._set_feedback_card(True, correct_text=correct_text, explanation=explanation)
        else:
            self._play_fail()
            btn.setStyleSheet(self._css_wrong)
            self._set_feedback_card(False, correct_text=correct_text, explanation=explanation)

        self._after_answer()

    def handle_tf_click(self, chosen: str):
        """Handle a true/false button click."""
        correct = (self.current_question.get("correct_answer") or "").strip().upper()
        explanation = self.current_question.get("explanation") or ""

        self.true_btn.setEnabled(False)
        self.false_btn.setEnabled(False)

        target_btn = self.true_btn if chosen == "T" else self.false_btn

        if chosen == correct:
            self.score += 1
            self._play_correct()
            target_btn.setStyleSheet(self._css_correct)
            self._set_feedback_card(True, correct_text=correct, explanation=explanation)
        else:
            self._play_fail()
            target_btn.setStyleSheet(self._css_wrong)
            self._set_feedback_card(False, correct_text=correct, explanation=explanation)

        self._after_answer()

    def handle_fill_submit(self):
        """Handle a fill-in-the-blank submission."""
        user = (self.fill_input.text() or "").strip().lower()
        correct = (self.current_question.get("correct_answer") or "").strip().lower()
        explanation = self.current_question.get("explanation") or ""

        self.fill_input.setEnabled(False)
        self.fill_submit.setEnabled(False)

        if user == correct:
            self.score += 1
            self._play_correct()
            self._set_feedback_card(True, correct_text=correct, explanation=explanation)
        else:
            self._play_fail()
            self._set_feedback_card(False, correct_text=correct, explanation=explanation)

        self._after_answer()

    def handle_bank_click(self, btn: QPushButton):
        """Handle a word bank button click."""
        chosen = (btn.text() or "").strip().lower()
        correct = (self.current_question.get("correct_answer") or "").strip().lower()
        explanation = self.current_question.get("explanation") or ""

        for b in self.bank_buttons:
            b.setEnabled(False)

        if chosen == correct:
            self.score += 1
            self._play_correct()
            btn.setStyleSheet(self._css_correct)
            self._set_feedback_card(True, correct_text=correct, explanation=explanation)
        else:
            self._play_fail()
            btn.setStyleSheet(self._css_wrong)
            self._set_feedback_card(False, correct_text=correct, explanation=explanation)

        self._after_answer()

    def next_question(self):
        """Advance to the next question in the list."""
        self.current_index += 1
        self.show_question()

    def finish_quiz(self):
        """Finalize the quiz, persist results, and show the finish page."""
        if self._quiz_finished:
            return
        self._quiz_finished = True

        total = len(self.questions)
        threshold = min(PASS_SCORE, total)
        passed = self.score >= threshold

        if self.selected_level is not None:
            self.db.mark_level_result(
                module=self.module,
                level=self.selected_level,
                score=self.score,
                total=total,
                passed=passed,
                max_level=MAX_LEVELS,
            )

        if passed:
            self._play_success()
        else:
            self._play_lose()

        pct = int((self.score / total) * 100) if total > 0 else 0
        self.finish_title.setText("Level Passed!" if passed else "Level Failed")
        self.finish_score.setText(f"Score: {self.score} / {total}")
        self.finish_percent.setText(f"Success: {pct}%")
        self.finish_bar.setValue(pct)

        if passed:
            self.finish_bar.setStyleSheet("""
                QProgressBar { background: rgba(255,255,255,0.70); border-radius: 9px; }
                QProgressBar::chunk { background: #7BCB8C; border-radius: 9px; }
            """)
        else:
            self.finish_bar.setStyleSheet("""
                QProgressBar { background: rgba(255,255,255,0.70); border-radius: 9px; }
                QProgressBar::chunk { background: #B35A55; border-radius: 9px; }
            """)

        next_level = (self.selected_level or 0) + 1
        show_next = False
        enabled_next = False
        if passed and next_level <= MAX_LEVELS:
            unlocked = set(self.db.get_unlocked_levels(self.module))
            has_questions = bool(self.db.get_questions_for_level(self.module, next_level))
            enabled_next = bool((next_level in unlocked) and has_questions)
            show_next = True

        self.next_level_btn.setVisible(bool(show_next))
        self.next_level_btn.setEnabled(bool(enabled_next))

        self.refresh_level_buttons()
        if callable(self.on_progress_changed):
            self.on_progress_changed()

        self.stack.setCurrentWidget(self.finish_page)
        self._apply_finish_scaling()

    def retry_level(self):
        """Restart the current level."""
        if self.selected_level is None:
            self.back_to_levels()
            return
        self.start_level(self.selected_level)

    def start_next_level(self):
        """Start the next level if available."""
        if self.selected_level is None:
            return
        nxt = self.selected_level + 1
        if nxt <= MAX_LEVELS:
            self.start_level(nxt)

    def back_to_levels(self):
        """Return to the level selection page."""
        self.refresh_level_buttons()
        self.stack.setCurrentWidget(self.level_select_page)
        self._levels_scaled_key = None
        self._apply_levels_scaling()

    def _debounced_image_resize_update(self):
        """Debounce resize operations for expensive image scaling."""
        self._img_resize_pending = False

        if self.stack.currentWidget() == self.quiz_page:
            self._apply_quiz_scaling()
            if self.question_image.isVisible() and self._current_pixmap and not self._current_pixmap.isNull():
                self._update_image_frame_size()
                self._apply_scaled_pixmap()
            self._apply_quiz_left_scaling()

        if self.stack.currentWidget() == self.level_select_page:
            self._apply_levels_scaling()

        if self.stack.currentWidget() == self.finish_page:
            self._apply_finish_scaling()

    def resizeEvent(self, event):
        """Schedule a debounced resize update."""
        super().resizeEvent(event)
        if not self._img_resize_pending:
            self._img_resize_pending = True
            QTimer.singleShot(0, self._debounced_image_resize_update)
