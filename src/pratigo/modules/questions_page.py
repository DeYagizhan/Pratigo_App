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
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap

from pratigo.ui.question_image_resolver import resolve_question_image_path


PASS_SCORE = 15  # 17 soruda 15 doğru


class QuestionsPage(QWidget):
    """
    Quiz Page (module-based) with:
    ✅ Shuffle enabled
    ✅ Correct image mapping even with shuffle
    ✅ Proper image size (1024x1024 handled)

    Key idea:
    - DB returns questions ordered by id (you fixed it).
    - We build image index mapping BEFORE shuffle (stable order).
    - Then we shuffle questions for random gameplay.
    - During show_question we resolve image via (qid -> index_within_type).
    """

    def __init__(
        self,
        db,
        module: str,
        on_back,
        on_progress_changed=None,
        audio=None,
        open_settings_callback=None,
        parent=None,
    ):
        super().__init__(parent)
        self.db = db
        self.module = module
        self.on_back = on_back
        self.on_progress_changed = on_progress_changed
        self.audio = audio
        self.open_settings_callback = open_settings_callback

        if self.db is None:
            raise ValueError("QuestionsPage requires a shared 'db' instance (got None).")
        if not self.module:
            raise ValueError("QuestionsPage requires a non-empty 'module'.")

        # quiz state
        self.selected_level: int | None = None
        self.questions: list[dict] = []
        self.current_index: int = 0
        self.current_question: dict | None = None
        self.score: int = 0
        self._quiz_finished = False

        # image mapping state
        # maps question_id -> index_within_type (0-based)
        self._img_index_map: dict[int, int] = {}
        self._current_pixmap: QPixmap | None = None

        root = QVBoxLayout(self)
        self.stack = QStackedLayout()
        root.addLayout(self.stack)

        self.level_select_page = self._build_level_select_page()
        self.quiz_page = self._build_quiz_page()
        self.finish_page = self._build_finish_page()

        self.stack.addWidget(self.level_select_page)  # 0
        self.stack.addWidget(self.quiz_page)          # 1
        self.stack.addWidget(self.finish_page)        # 2

        self.refresh_level_buttons()
        self.stack.setCurrentWidget(self.level_select_page)

    # =========================================================
    # AUDIO
    # =========================================================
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

    # =========================================================
    # UTIL
    # =========================================================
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

    def _open_settings(self):
        self._play_click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    def _header_row(self, title_text: str, back_fn):
        row = QHBoxLayout()

        btn_back = QPushButton("← Back")
        btn_back.setMinimumHeight(34)
        btn_back.clicked.connect(lambda: (self._play_click(), back_fn()))

        title = QLabel(title_text)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: bold;")

        btn_settings = QPushButton("⚙ Settings")
        btn_settings.setMinimumHeight(34)
        btn_settings.clicked.connect(self._open_settings)

        row.addWidget(btn_back, 0, Qt.AlignmentFlag.AlignLeft)
        row.addWidget(title, 1)
        row.addWidget(btn_settings, 0, Qt.AlignmentFlag.AlignRight)
        return row

    def _update_quiz_progress_ui(self):
        total = max(1, len(self.questions))
        current = min(self.current_index + 1, total)
        self.quiz_progress_label.setText(f"Question {current}/{total}")
        self.quiz_progress_bar.setValue(int((current / total) * 100))

    # =========================================================
    # QUESTION TYPE NORMALIZATION
    # =========================================================
    def _normalize_qtype(self, qtype: str) -> str:
        qt = (qtype or "").strip().lower()

        # MCQ variants
        if qt in ("multiple choice", "mcq", "multiple-choice", "multiplechoice"):
            return "mcq"

        # Fill blank variants
        if qt in ("fill_blank", "fill blank", "fill-in-the-blank", "fill in the blank"):
            return "fill_blank"

        # Word bank
        if qt in ("word_bank_gap", "word bank gap", "wordbank_gap"):
            return "word_bank_gap"

        # Dialogue MCQ
        if qt in ("dialogue_mcq", "dialogue mcq"):
            return "dialogue_mcq"

        # True/False
        if qt in ("tf", "true/false", "true false", "true-false"):
            return "tf"

        return qt

    # =========================================================
    # IMAGE INDEX MAP (THE CORE FIX)
    # =========================================================
    def _build_img_index_map_for_level(self, stable_questions: list[dict]):
        """
        IMPORTANT:
        - stable_questions MUST be stable order (ORDER BY id from DB)
        - we count per type and map qid -> index_within_type (0-based)

        This mapping stays valid even after shuffle.
        """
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

    # =========================================================
    # IMAGE RENDERING (SIZE FIX)
    # =========================================================
    def _assets_dir(self) -> Path:
        # src/pratigo/modules/questions_page.py -> parents[1] = src/pratigo
        return Path(__file__).resolve().parents[1] / "assets"

    def _update_question_image(self):
        if self.selected_level is None or not self.current_question:
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
            return

        qtype = self._normalize_qtype(self.current_question.get("question_type") or "")
        qid = self.current_question.get("id")

        idx_in_type = None
        if isinstance(qid, int):
            idx_in_type = self._img_index_map.get(qid)

        if idx_in_type is None:
            # fallback: don't show image rather than wrong image
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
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
            return

        pix = QPixmap(str(img_path))
        if pix.isNull():
            self.question_image.hide()
            self.question_image.clear()
            self._current_pixmap = None
            return

        self._current_pixmap = pix
        self._update_image_frame_size()
        self._apply_scaled_pixmap()


    def _update_image_frame_size(self):
        """
        Make image frame responsive:
        - target height = 45% of window height
        - clamp to [240, 520]
        """
        h = max(1, self.height())
        target = int(h * 0.45)

        # clamp (feel free to tune)
        target = max(240, min(520, target))

        self.question_image.setFixedHeight(target)


    def _apply_scaled_pixmap(self):
        if not self._current_pixmap or self._current_pixmap.isNull():
            return

        # Fit into label size without distortion
        w = max(200, self.question_image.width())
        h = max(200, self.question_image.height())

        scaled = self._current_pixmap.scaled(
            w,
            h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.question_image.setPixmap(scaled)
        self.question_image.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "question_image") and self.question_image.isVisible():
            self._update_image_frame_size()
            self._apply_scaled_pixmap()


    # =========================================================
    # PAGE 1: LEVEL SELECT
    # =========================================================
    def _build_level_select_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addLayout(self._header_row(f"{self._module_title()} - Questions", self.on_back))

        info = QLabel("Choose a level. Locked levels cannot be started.")
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        self.level_buttons: list[QPushButton] = []
        for lvl in range(1, 11):
            btn = QPushButton(f"Level {lvl}")
            btn.setMinimumHeight(38)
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
    # PAGE 2: QUIZ
    # =========================================================
    def _build_quiz_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addLayout(self._header_row(f"{self._module_title()} - Quiz", self.back_to_levels))

        prog_row = QHBoxLayout()
        self.quiz_progress_label = QLabel("Question 0/0")
        self.quiz_progress_label.setStyleSheet("font-size: 12px;")
        prog_row.addWidget(self.quiz_progress_label, 0, Qt.AlignmentFlag.AlignLeft)

        self.quiz_progress_bar = QProgressBar()
        self.quiz_progress_bar.setRange(0, 100)
        self.quiz_progress_bar.setValue(0)
        self.quiz_progress_bar.setTextVisible(False)
        self.quiz_progress_bar.setFixedHeight(10)
        self.quiz_progress_bar.setStyleSheet(
            """
            QProgressBar { border: 0px; background: #2b2b2b; border-radius: 5px; }
            QProgressBar::chunk { background: #5e81ac; border-radius: 5px; }
            """
        )
        prog_row.addWidget(self.quiz_progress_bar, 1)
        layout.addLayout(prog_row)

        # ✅ IMAGE FRAME FIX (prevents 1024x1024 from breaking layout)
        self.question_image = QLabel()
        self.question_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.question_image.setMinimumHeight(220)

        # ✅ allow growth; we will control height dynamically
        self.question_image.setMaximumHeight(9999)

        # optional: make it expand horizontally too
        self.question_image.setSizePolicy(
            self.question_image.sizePolicy().horizontalPolicy(),
            self.question_image.sizePolicy().verticalPolicy()
        )

        self.question_image.setStyleSheet("border: 0px;")
        self.question_image.hide()
        layout.addWidget(self.question_image)

        self.question_label = QLabel("")
        self.question_label.setWordWrap(True)
        self.question_label.setStyleSheet("font-size: 16px; margin-top: 10px;")
        layout.addWidget(self.question_label)

        # MCQ options (NO click sound)
        self.options_layout = QVBoxLayout()
        self.option_buttons: list[QPushButton] = []
        for _ in range(4):
            btn = QPushButton("")
            btn.setVisible(False)
            btn.setMinimumHeight(40)
            btn.clicked.connect(lambda _, b=btn: self._safe(self.handle_option_click, b))
            self.option_buttons.append(btn)
            self.options_layout.addWidget(btn)
        layout.addLayout(self.options_layout)

        # TF options (NO click sound)
        self.tf_layout = QHBoxLayout()
        self.true_btn = QPushButton("True")
        self.false_btn = QPushButton("False")
        self.true_btn.setVisible(False)
        self.false_btn.setVisible(False)
        self.true_btn.setMinimumHeight(40)
        self.false_btn.setMinimumHeight(40)
        self.true_btn.clicked.connect(lambda: self._safe(self.handle_tf_click, "T"))
        self.false_btn.clicked.connect(lambda: self._safe(self.handle_tf_click, "F"))
        self.tf_layout.addWidget(self.true_btn)
        self.tf_layout.addWidget(self.false_btn)
        layout.addLayout(self.tf_layout)

        # Fill blank submit
        self.fill_input = QLineEdit()
        self.fill_input.setPlaceholderText("Type the missing word.")
        self.fill_submit = QPushButton("Submit")
        self.fill_submit.clicked.connect(lambda: (self._play_click(), self._safe(self.handle_fill_submit)))
        self.fill_input.setVisible(False)
        self.fill_submit.setVisible(False)
        layout.addWidget(self.fill_input)
        layout.addWidget(self.fill_submit)

        # Word bank options (NO click)
        self.bank_grid = QGridLayout()
        self.bank_buttons: list[QPushButton] = []
        for i in range(6):
            b = QPushButton("")
            b.setVisible(False)
            b.setMinimumHeight(40)
            b.clicked.connect(lambda _, bb=b: self._safe(self.handle_bank_click, bb))
            self.bank_buttons.append(b)
            self.bank_grid.addWidget(b, i // 3, i % 3)
        layout.addLayout(self.bank_grid)

        self.feedback_label = QLabel("")
        self.feedback_label.setWordWrap(True)
        layout.addWidget(self.feedback_label)

        controls = QHBoxLayout()
        self.next_btn = QPushButton("Next")
        self.next_btn.setEnabled(False)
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
        layout = QVBoxLayout(page)

        layout.addLayout(self._header_row(f"{self._module_title()} - Result", self.back_to_levels))

        self.finish_title = QLabel("Finished")
        self.finish_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.finish_title.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(self.finish_title)

        self.finish_score = QLabel("Score: 0 / 0")
        self.finish_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.finish_score)

        self.finish_percent = QLabel("Success: 0%")
        self.finish_percent.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.finish_percent)

        self.finish_bar = QProgressBar()
        self.finish_bar.setRange(0, 100)
        self.finish_bar.setValue(0)
        self.finish_bar.setTextVisible(False)
        self.finish_bar.setFixedHeight(14)
        self.finish_bar.setStyleSheet(
            """
            QProgressBar { border: 0px; background: #2b2b2b; border-radius: 7px; }
            QProgressBar::chunk { background: #5e81ac; border-radius: 7px; }
            """
        )
        layout.addWidget(self.finish_bar)

        layout.addStretch()

        row = QHBoxLayout()
        self.retry_btn = QPushButton("Retry")
        self.retry_btn.setMinimumHeight(40)
        self.retry_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.retry_level)))

        self.back_finish_btn = QPushButton("Back to Levels")
        self.back_finish_btn.setMinimumHeight(40)
        self.back_finish_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.back_to_levels)))

        row.addWidget(self.retry_btn)
        row.addWidget(self.back_finish_btn)
        layout.addLayout(row)

        self.next_level_btn = QPushButton("Next Level")
        self.next_level_btn.setMinimumHeight(42)
        self.next_level_btn.setEnabled(False)
        self.next_level_btn.clicked.connect(lambda: (self._play_click(), self._safe(self.start_next_level)))
        layout.addWidget(self.next_level_btn)

        layout.addStretch()
        return page

    def _set_finish_bar_style(self, passed: bool):
        color = "#2e8b57" if passed else "#b22222"
        self.finish_bar.setStyleSheet(
            f"""
            QProgressBar {{ border: 0px; background: #2b2b2b; border-radius: 7px; }}
            QProgressBar::chunk {{ background: {color}; border-radius: 7px; }}
            """
        )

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

        # ✅ Build mapping BEFORE shuffle (stable order from DB ORDER BY id)
        self._build_img_index_map_for_level(stable_q)

        # ✅ Shuffle for gameplay (your requirement)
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

        # ✅ Update image
        self._update_question_image()

        if qtype == "tf":
            statement = self.current_question.get("statement") or ""
            self.question_label.setText(statement)
            self.true_btn.setVisible(True)
            self.false_btn.setVisible(True)
            return

        if qtype == "fill_blank":
            sent = self.current_question.get("sentence_with_gap") or ""
            self.question_label.setText(sent)
            self.fill_input.setVisible(True)
            self.fill_submit.setVisible(True)
            self.fill_input.setFocus()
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
            return

        if qtype == "dialogue_mcq":
            dialogue = self.current_question.get("dialogue") or ""
            q = self.current_question.get("question") or ""
            self.question_label.setText(f"{dialogue}\n\n{q}")
            self._show_mcq_options()
            return

        if qtype == "mcq":
            q = self.current_question.get("question") or ""
            self.question_label.setText(q)
            self._show_mcq_options()
            return

        self.question_label.setText("⚠️ Unsupported question type. Click Next to continue.")
        self.next_btn.setEnabled(True)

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
                max_level=10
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
        self._set_finish_bar_style(passed)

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
