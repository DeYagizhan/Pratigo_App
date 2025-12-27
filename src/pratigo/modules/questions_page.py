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
    QScrollArea,
    QSizePolicy,
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QColor

from pratigo.ui.question_image_resolver import resolve_question_image_path
from pratigo.ui.top_bar import TopBar


PASS_SCORE = 15  # 17 soruda 15 doğru


class QuestionsPage(QWidget):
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
        super().__init__(parent)
        self.db = db
        self.module = module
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
        self._last_scaled_key: tuple[int, int] | None = None

        # keep topbars for avatar refresh
        self._topbars: list[TopBar] = []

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
        if self.audio:
            self.audio.play_click()

    def _play_correct(self):
        if self.audio:
            self.audio.play_correct()

    def _play_fail(self):
        if self.audio:
            self.audio.play_fail()

    def _play_success(self):
        if self.audio:
            self.audio.play_success()

    def _play_lose(self):
        if self.audio:
            self.audio.play_lose()

    # -------------------------
    def _module_title(self) -> str:
        if self.module == "technical_services":
            return "Technical Services"
        return self.module.replace("_", " ").title()

    def _safe(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception:
            tb = traceback.format_exc()
            print("\n=== ERROR (QuestionsPage) ===\n", tb)
            if hasattr(self, "question_label"):
                self.question_label.setText(
                    "❌ Internal error occurred.\n\n"
                    "Please check the terminal output (traceback) and send it."
                )
            if hasattr(self, "feedback_label"):
                self.feedback_label.setText("")
            if hasattr(self, "next_btn"):
                self.next_btn.setEnabled(False)
            return None

    # -------------------------
    # TopBar actions
    # -------------------------
    def _open_settings(self):
        self._play_click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    def _open_profile(self):
        self._play_click()
        if callable(self.open_profile_callback):
            self.open_profile_callback()

    def _go_home(self):
        self._play_click()
        if callable(self.go_home_callback):
            self.go_home_callback()

    def _get_avatar_path(self):
        if callable(self.get_avatar_path):
            return self.get_avatar_path()
        return None

    def _assets_dir(self) -> Path:
        return Path(__file__).resolve().parents[1] / "assets"

    def _get_logo_path(self):
        p = self._assets_dir() / "brand" / "app_icon.png"
        return p if p.exists() else None

    def refresh_topbars(self):
        for tb in self._topbars:
            try:
                tb.refresh_avatar()
            except Exception:
                pass

    def _make_topbar(self, title: str, on_back):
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
        total = max(1, len(self.questions))
        current = min(self.current_index + 1, total)
        self.quiz_progress_label.setText(f"Question {current}/{total}")
        self.quiz_progress_bar.setValue(int((current / total) * 100))

    # -------------------------
    def _normalize_qtype(self, qtype: str) -> str:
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

    def _build_img_index_map_for_level(self, stable_questions: list[dict]):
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

    def _update_question_image(self):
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

    def _calc_target_image_height(self) -> int:
        h = max(1, self.height())
        target = int(h * 0.40)
        return max(220, min(520, target))

    def _update_image_frame_size(self):
        target = self._calc_target_image_height()
        cur_h = self.question_image.height() if hasattr(self, "question_image") else 0

        if self._last_img_target_h is not None and target == self._last_img_target_h:
            return
        if abs(target - cur_h) <= 3:
            return

        self._last_img_target_h = target
        self.question_image.setFixedHeight(target)

    def _apply_scaled_pixmap(self):
        if not self._current_pixmap or self._current_pixmap.isNull():
            return

        w = max(200, self.question_image.width())
        h = max(200, self.question_image.height())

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

    def _debounced_image_resize_update(self):
        self._img_resize_pending = False
        if not hasattr(self, "question_image"):
            return
        if not self.question_image.isVisible():
            return
        if not self._current_pixmap or self._current_pixmap.isNull():
            return
        self._update_image_frame_size()
        self._apply_scaled_pixmap()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "question_image") and self.question_image.isVisible():
            if not self._img_resize_pending:
                self._img_resize_pending = True
                QTimer.singleShot(0, self._debounced_image_resize_update)

    # =========================================================
    # PAGE 1: LEVEL SELECT
    # =========================================================
    def _build_level_select_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName(f"QuestionsRoot_{self.module}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        tb = self._make_topbar(f"{self._module_title()} – Questions", on_back=self.on_back)
        layout.addWidget(tb)

        info = QLabel("Choose a level. Locked levels cannot be started.")
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        self.level_buttons: list[QPushButton] = []
        for lvl in range(1, 11):
            btn = QPushButton(f"Level {lvl}")
            btn.setMinimumHeight(46)
            self._apply_soft_shadow(btn, blur=22, y=8, alpha=55)
            btn.clicked.connect(lambda _, x=lvl: (self._play_click(), self._safe(self.start_level, x)))
            self.level_buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()
        return page

    def refresh_level_buttons(self):
        unlocked = set(self.db.get_unlocked_levels(self.module))
        for lvl, btn in enumerate(self.level_buttons, start=1):
            has_questions = bool(self.db.get_questions_for_level(self.module, lvl))
            if (lvl in unlocked) and has_questions:
                btn.setEnabled(True)
                btn.setText(f"Level {lvl} – available")
            else:
                btn.setEnabled(False)
                btn.setText(f"Level {lvl} – {'no questions' if not has_questions else 'locked'}")

    # =========================================================
    # PAGE 2: QUIZ (SCROLL FIX)
    # =========================================================
    def _build_quiz_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName(f"QuestionsRoot_{self.module}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        tb = self._make_topbar(f"{self._module_title()} – Quiz", on_back=self.back_to_levels)
        layout.addWidget(tb)

        # Progress row
        prog_row = QHBoxLayout()
        self.quiz_progress_label = QLabel("Question 0/0")
        prog_row.addWidget(self.quiz_progress_label, 0, Qt.AlignmentFlag.AlignLeft)

        self.quiz_progress_bar = QProgressBar()
        self.quiz_progress_bar.setRange(0, 100)
        self.quiz_progress_bar.setValue(0)
        self.quiz_progress_bar.setTextVisible(False)
        self.quiz_progress_bar.setFixedHeight(14)
        prog_row.addWidget(self.quiz_progress_bar, 1)

        layout.addLayout(prog_row)

        # SCROLL AREA (fix overflow)
        self.quiz_scroll = QScrollArea()
        self.quiz_scroll.setWidgetResizable(True)
        self.quiz_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.quiz_scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        self.quiz_scroll_content = QWidget()
        self.quiz_scroll_content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.quiz_scroll.setWidget(self.quiz_scroll_content)

        scroll_layout = QVBoxLayout(self.quiz_scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(12)

        # Card
        self.quiz_card = QWidget()
        self.quiz_card.setProperty("class", "Card")
        self._apply_soft_shadow(self.quiz_card, blur=34, y=12, alpha=55)

        card_layout = QVBoxLayout(self.quiz_card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(12)

        self.question_image = QLabel()
        self.question_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.question_image.setMinimumHeight(220)
        self.question_image.hide()
        card_layout.addWidget(self.question_image)

        self.question_label = QLabel("")
        self.question_label.setWordWrap(True)
        self.question_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        self.question_label.setStyleSheet("font-size: 18px; font-weight: 800;")
        card_layout.addWidget(self.question_label)

        # MCQ options
        self.options_layout = QVBoxLayout()
        self.option_buttons: list[QPushButton] = []
        for _ in range(4):
            btn = QPushButton("")
            btn.setVisible(False)
            btn.setMinimumHeight(46)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._apply_soft_shadow(btn, blur=18, y=7, alpha=50)
            btn.clicked.connect(lambda _, b=btn: self._safe(self.handle_option_click, b))
            self.option_buttons.append(btn)
            self.options_layout.addWidget(btn)
        card_layout.addLayout(self.options_layout)

        # TF options
        self.tf_layout = QHBoxLayout()
        self.true_btn = QPushButton("True")
        self.false_btn = QPushButton("False")
        for b in (self.true_btn, self.false_btn):
            b.setVisible(False)
            b.setMinimumHeight(46)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._apply_soft_shadow(self.true_btn, blur=18, y=7, alpha=50)
        self._apply_soft_shadow(self.false_btn, blur=18, y=7, alpha=50)
        self.true_btn.clicked.connect(lambda: self._safe(self.handle_tf_click, "T"))
        self.false_btn.clicked.connect(lambda: self._safe(self.handle_tf_click, "F"))
        self.tf_layout.addWidget(self.true_btn)
        self.tf_layout.addWidget(self.false_btn)
        card_layout.addLayout(self.tf_layout)

        # Fill blank
        self.fill_input = QLineEdit()
        self.fill_input.setPlaceholderText("Type the missing word.")
        self.fill_submit = QPushButton("Submit")
        self._apply_soft_shadow(self.fill_submit, blur=20, y=8, alpha=55)
        self.fill_submit.clicked.connect(lambda: (self._play_click(), self._safe(self.handle_fill_submit)))
        self.fill_input.setVisible(False)
        self.fill_submit.setVisible(False)
        card_layout.addWidget(self.fill_input)
        card_layout.addWidget(self.fill_submit)

        # Word bank
        self.bank_grid = QGridLayout()
        self.bank_buttons: list[QPushButton] = []
        for i in range(6):
            b = QPushButton("")
            b.setVisible(False)
            b.setMinimumHeight(46)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._apply_soft_shadow(b, blur=18, y=7, alpha=50)
            b.clicked.connect(lambda _, bb=b: self._safe(self.handle_bank_click, bb))
            self.bank_buttons.append(b)
            self.bank_grid.addWidget(b, i // 3, i % 3)
        card_layout.addLayout(self.bank_grid)

        self.feedback_label = QLabel("")
        self.feedback_label.setWordWrap(True)
        self.feedback_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        card_layout.addWidget(self.feedback_label)

        scroll_layout.addWidget(self.quiz_card)
        scroll_layout.addStretch()

        # Add scroll area to page
        layout.addWidget(self.quiz_scroll, 1)

        # CONTROLS OUTSIDE SCROLL (always visible)
        controls = QHBoxLayout()
        self.next_btn = QPushButton("Next")
        self._apply_soft_shadow(self.next_btn, blur=22, y=8, alpha=55)
        self.next_btn.setEnabled(False)
        self.next_btn.setMinimumHeight(52)
        self.next_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.next_question)))
        controls.addStretch()
        controls.addWidget(self.next_btn)
        layout.addLayout(controls)

        return page

    # =========================================================
    # PAGE 3: FINISH
    # =========================================================
    def _build_finish_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName(f"QuestionsRoot_{self.module}")
        page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        tb = self._make_topbar(f"{self._module_title()} – Result", on_back=self.back_to_levels)
        layout.addWidget(tb)

        self.finish_card = QWidget()
        self.finish_card.setProperty("class", "Card")
        self._apply_soft_shadow(self.finish_card, blur=34, y=12, alpha=55)

        c = QVBoxLayout(self.finish_card)
        c.setContentsMargins(22, 20, 22, 20)
        c.setSpacing(10)

        self.finish_title = QLabel("Finished")
        self.finish_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_title.setStyleSheet("font-size: 22px; font-weight: 900;")
        c.addWidget(self.finish_title)

        self.finish_score = QLabel("Score: 0 / 0")
        self.finish_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c.addWidget(self.finish_score)

        self.finish_percent = QLabel("Success: 0%")
        self.finish_percent.setAlignment(Qt.AlignmentFlag.AlignCenter)
        c.addWidget(self.finish_percent)

        self.finish_bar = QProgressBar()
        self.finish_bar.setRange(0, 100)
        self.finish_bar.setValue(0)
        self.finish_bar.setTextVisible(False)
        self.finish_bar.setFixedHeight(14)
        c.addWidget(self.finish_bar)

        layout.addWidget(self.finish_card)

        row = QHBoxLayout()
        self.retry_btn = QPushButton("Retry")
        self.retry_btn.setMinimumHeight(46)
        self._apply_soft_shadow(self.retry_btn, blur=22, y=8, alpha=55)
        self.retry_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.retry_level)))

        self.back_finish_btn = QPushButton("Back to Levels")
        self.back_finish_btn.setMinimumHeight(46)
        self._apply_soft_shadow(self.back_finish_btn, blur=22, y=8, alpha=55)
        self.back_finish_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.back_to_levels)))

        row.addWidget(self.retry_btn)
        row.addWidget(self.back_finish_btn)
        layout.addLayout(row)

        self.next_level_btn = QPushButton("Next Level")
        self.next_level_btn.setMinimumHeight(48)
        self._apply_soft_shadow(self.next_level_btn, blur=24, y=9, alpha=60)
        self.next_level_btn.setEnabled(False)
        self.next_level_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.start_next_level)))
        layout.addWidget(self.next_level_btn)

        layout.addStretch()
        return page

    # =========================================================
    # FLOW
    # =========================================================
    def start_level(self, level: int):
        self.selected_level = level
        self._quiz_finished = False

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

    def hide_all_inputs(self):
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

    def _scroll_to_top(self):
        try:
            self.quiz_scroll.verticalScrollBar().setValue(0)
        except Exception:
            pass

    def show_question(self):
        self.feedback_label.setText("")
        self.next_btn.setEnabled(False)
        self.hide_all_inputs()

        if self.current_index >= len(self.questions):
            self.finish_quiz()
            return

        self._update_quiz_progress_ui()
        self.current_question = self.questions[self.current_index]
        qtype = self._normalize_qtype(self.current_question.get("question_type") or "")

        self._update_question_image()

        if qtype == "tf":
            statement = self.current_question.get("statement") or ""
            self.question_label.setText(statement)
            self.true_btn.setVisible(True)
            self.false_btn.setVisible(True)
            self._scroll_to_top()
            return

        if qtype == "fill_blank":
            sent = self.current_question.get("sentence_with_gap") or ""
            self.question_label.setText(sent)
            self.fill_input.setVisible(True)
            self.fill_submit.setVisible(True)
            self.fill_input.setFocus()
            self._scroll_to_top()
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
            self._scroll_to_top()
            return

        if qtype == "dialogue_mcq":
            dialogue = self.current_question.get("dialogue") or ""
            q = self.current_question.get("question") or ""
            self.question_label.setText(f"{dialogue}\n\n{q}")
            self._show_mcq_options()
            self._scroll_to_top()
            return

        if qtype == "mcq":
            q = self.current_question.get("question") or ""
            self.question_label.setText(q)
            self._show_mcq_options()
            self._scroll_to_top()
            return

        self.question_label.setText("⚠️ Unsupported question type. Click Next to continue.")
        self.next_btn.setEnabled(True)
        self._scroll_to_top()

    def _show_mcq_options(self):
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

    def _after_answer(self):
        is_last = (self.current_index == len(self.questions) - 1)
        if is_last:
            QTimer.singleShot(300, lambda: self._safe(self.finish_quiz))
        else:
            self.next_btn.setEnabled(True)

    def handle_option_click(self, btn: QPushButton):
        chosen_key = btn.property("opt_key")
        correct_key = (self.current_question.get("correct_option") or "").strip().lower()
        explanation = self.current_question.get("explanation") or ""

        correct_text = ""
        for b in self.option_buttons:
            if (b.property("opt_key") or "") == correct_key:
                correct_text = b.text()
                break

        for b in self.option_buttons:
            b.setEnabled(False)

        if chosen_key == correct_key:
            self.score += 1
            self._play_correct()
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
            self._play_fail()
            self.feedback_label.setText(f"❌ Wrong.\nCorrect answer: {correct_text}\n\n{explanation}")

        self._after_answer()

    def handle_tf_click(self, chosen: str):
        correct = (self.current_question.get("correct_answer") or "").strip().upper()
        explanation = self.current_question.get("explanation") or ""

        self.true_btn.setEnabled(False)
        self.false_btn.setEnabled(False)

        if chosen == correct:
            self.score += 1
            self._play_correct()
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
            self._play_fail()
            self.feedback_label.setText(f"❌ Wrong.\nCorrect answer: {correct}\n\n{explanation}")

        self._after_answer()

    def handle_fill_submit(self):
        user = (self.fill_input.text() or "").strip().lower()
        correct = (self.current_question.get("correct_answer") or "").strip().lower()
        explanation = self.current_question.get("explanation") or ""

        self.fill_input.setEnabled(False)
        self.fill_submit.setEnabled(False)

        if user == correct:
            self.score += 1
            self._play_correct()
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
            self._play_fail()
            self.feedback_label.setText(f"❌ Wrong.\nCorrect answer: {correct}\n\n{explanation}")

        self._after_answer()

    def handle_bank_click(self, btn: QPushButton):
        chosen = (btn.text() or "").strip().lower()
        correct = (self.current_question.get("correct_answer") or "").strip().lower()
        explanation = self.current_question.get("explanation") or ""

        for b in self.bank_buttons:
            b.setEnabled(False)

        if chosen == correct:
            self.score += 1
            self._play_correct()
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
            self._play_fail()
            self.feedback_label.setText(f"❌ Wrong.\nCorrect answer: {correct}\n\n{explanation}")

        self._after_answer()

    def next_question(self):
        self.current_index += 1
        self.show_question()

    def finish_quiz(self):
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
                max_level=10,
            )

        if passed:
            self._play_success()
        else:
            self._play_lose()

        pct = int((self.score / total) * 100) if total > 0 else 0
        self.finish_title.setText("✅ Level Passed!" if passed else "❌ Level Failed")
        self.finish_score.setText(f"Score: {self.score} / {total}")
        self.finish_percent.setText(f"Success: {pct}%")
        self.finish_bar.setValue(pct)

        next_level = (self.selected_level or 0) + 1
        if next_level <= 10:
            unlocked = set(self.db.get_unlocked_levels(self.module))
            has_questions = bool(self.db.get_questions_for_level(self.module, next_level))
            self.next_level_btn.setEnabled(bool(passed and (next_level in unlocked) and has_questions))
        else:
            self.next_level_btn.setEnabled(False)

        self.refresh_level_buttons()
        if callable(self.on_progress_changed):
            self.on_progress_changed()

        self.stack.setCurrentWidget(self.finish_page)

    def retry_level(self):
        if self.selected_level is None:
            self.back_to_levels()
            return
        self.start_level(self.selected_level)

    def start_next_level(self):
        if self.selected_level is None:
            return
        nxt = self.selected_level + 1
        if nxt <= 10:
            self.start_level(nxt)

    def back_to_levels(self):
        self.refresh_level_buttons()
        self.stack.setCurrentWidget(self.level_select_page)
