import random
import traceback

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
)
from PyQt6.QtCore import Qt, QTimer


PASS_SCORE = 15  # 17 sorudan 15 doğru


class MedicalQuestionsPage(QWidget):
    """
    Screens:
    1) Level Select (locked/unlocked)
    2) Quiz Screen (supports 5 types):
        - multiple choice
        - fill-in-the-blank
        - word_bank_gap
        - dialogue_mcq
        - tf
    """

    # ✅ db parametresi eklendi (shared db kullanacağız)
    def __init__(self, on_back, on_progress_changed=None, db=None, parent=None):
        super().__init__(parent)
        self.on_back = on_back
        self.on_progress_changed = on_progress_changed

        # ✅ Artık burada DB oluşturma / tablo init YOK
        # Bunlar bootstrap_database() tarafından app açılışında 1 kez yapılır.
        self.db = db
        if self.db is None:
            raise ValueError("MedicalQuestionsPage requires a shared 'db' instance (got None).")

        # quiz state
        self.selected_level: int | None = None
        self.questions: list[dict] = []
        self.current_index: int = 0
        self.current_question: dict | None = None
        self.score: int = 0
        self._quiz_finished = False  # double-finish protection

        # root layout
        root = QVBoxLayout(self)
        self.stack = QStackedLayout()
        root.addLayout(self.stack)

        # pages
        self.level_select_page = self._build_level_select_page()
        self.quiz_page = self._build_quiz_page()

        self.stack.addWidget(self.level_select_page)  # index 0
        self.stack.addWidget(self.quiz_page)          # index 1

        self.refresh_level_buttons()
        self.stack.setCurrentWidget(self.level_select_page)

    # =========================================================
    # SAFETY WRAPPER (prevents app from closing on exceptions)
    # =========================================================
    def _safe(self, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception:
            tb = traceback.format_exc()
            print("\n=== ERROR (MedicalQuestionsPage) ===\n", tb)
            # no popup (you asked), show on UI:
            self.question_label.setText(
                "❌ Internal error occurred.\n\n"
                "Please check the terminal output (traceback) and send it to fix quickly."
            )
            self.feedback_label.setText("")
            self.next_btn.setEnabled(False)
            return None

    # =========================================================
    # PAGE 1: LEVEL SELECT
    # =========================================================
    def _build_level_select_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        title = QLabel("Medical - Questions")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        info = QLabel("Choose a level. Locked levels cannot be started.")
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        self.level_buttons: list[QPushButton] = []
        for lvl in range(1, 11):
            btn = QPushButton(f"Level {lvl}")
            btn.setMinimumHeight(38)
            btn.clicked.connect(lambda _, x=lvl: self._safe(self.start_level, x))
            self.level_buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()

        back_btn = QPushButton("Back")
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(self.on_back)
        layout.addWidget(back_btn)

        return page

    def refresh_level_buttons(self):
        unlocked = set(self.db.get_unlocked_levels("medical"))

        for lvl, btn in enumerate(self.level_buttons, start=1):
            has_questions = bool(self.db.get_questions_for_level("medical", lvl))
            if (lvl in unlocked) and has_questions:
                btn.setEnabled(True)
                btn.setText(f"Level {lvl} – available")
            else:
                btn.setEnabled(False)
                if not has_questions:
                    btn.setText(f"Level {lvl} – no questions")
                else:
                    btn.setText(f"Level {lvl} – locked")

    # =========================================================
    # PAGE 2: QUIZ
    # =========================================================
    def _build_quiz_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.quiz_title = QLabel("Medical - Quiz")
        self.quiz_title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(self.quiz_title)

        self.question_label = QLabel("")
        self.question_label.setWordWrap(True)
        self.question_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.question_label.setStyleSheet("font-size: 16px; margin-top: 10px;")
        layout.addWidget(self.question_label)

        # MCQ buttons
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

        # TF buttons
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

        # Fill blank
        self.fill_layout = QVBoxLayout()
        self.fill_input = QLineEdit()
        self.fill_input.setPlaceholderText("Type the missing word...")
        self.fill_submit = QPushButton("Submit")
        self.fill_submit.clicked.connect(lambda: self._safe(self.handle_fill_submit))
        self.fill_input.setVisible(False)
        self.fill_submit.setVisible(False)
        self.fill_layout.addWidget(self.fill_input)
        self.fill_layout.addWidget(self.fill_submit)
        layout.addLayout(self.fill_layout)

        # Word bank (6)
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
        self.back_levels_btn = QPushButton("Back to Levels")
        self.back_levels_btn.clicked.connect(lambda: self._safe(self.back_to_levels))

        self.next_btn = QPushButton("Next")
        self.next_btn.setEnabled(False)
        self.next_btn.clicked.connect(lambda: self._safe(self.next_question))

        controls.addWidget(self.back_levels_btn)
        controls.addWidget(self.next_btn)
        layout.addLayout(controls)

        return page

    # =========================================================
    # FLOW
    # =========================================================
    def start_level(self, level: int):
        self.selected_level = level
        self._quiz_finished = False

        all_q = self.db.get_questions_for_level("medical", level)
        if not all_q:
            QMessageBox.warning(self, "No Data", f"No questions found for Level {level}.")
            return

        random.shuffle(all_q)

        self.questions = all_q
        self.current_index = 0
        self.score = 0

        self.quiz_title.setText(f"Medical - Quiz (Level {level})")
        self.stack.setCurrentWidget(self.quiz_page)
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

        self.current_question = self.questions[self.current_index]
        qtype = (self.current_question.get("question_type") or "").strip().lower()

        # TF
        if qtype in ("tf", "true/false", "true false"):
            statement = self.current_question.get("statement") or ""
            self.question_label.setText(statement)
            self.true_btn.setVisible(True)
            self.false_btn.setVisible(True)
            return

        # Fill blank
        if qtype in ("fill-in-the-blank", "fill in the blank", "fill_blank"):
            sent = self.current_question.get("sentence_with_gap") or ""
            self.question_label.setText(sent)
            self.fill_input.setVisible(True)
            self.fill_submit.setVisible(True)
            self.fill_input.setFocus()
            return

        # Word bank
        if qtype in ("word_bank_gap", "word bank gap"):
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

        # Dialogue MCQ
        if qtype in ("dialogue_mcq", "dialogue mcq"):
            dialogue = self.current_question.get("dialogue") or ""
            q = self.current_question.get("question") or ""
            self.question_label.setText(f"{dialogue}\n\n{q}")
            self._show_mcq_options()
            return

        # MCQ
        if qtype in ("multiple choice", "mcq"):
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

    # =========================================================
    # ANSWERS
    # =========================================================
    def _after_answer(self):
        """If last question answered, auto-finish safely (no extra Next needed)."""
        is_last = (self.current_index == len(self.questions) - 1)
        if is_last:
            # show result in 300ms after user sees feedback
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
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
            self.feedback_label.setText(f"❌ Wrong.\nCorrect answer: {correct_text}\n\n{explanation}")

        self._after_answer()

    def handle_tf_click(self, chosen: str):
        correct = (self.current_question.get("correct_answer") or "").strip().upper()
        explanation = self.current_question.get("explanation") or ""

        self.true_btn.setEnabled(False)
        self.false_btn.setEnabled(False)

        if chosen == correct:
            self.score += 1
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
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
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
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
            self.feedback_label.setText(f"✅ Correct!\n\n{explanation}")
        else:
            self.feedback_label.setText(f"❌ Wrong.\nCorrect answer: {correct}\n\n{explanation}")

        self._after_answer()

    # =========================================================
    # NAVIGATION + FINISH
    # =========================================================
    def next_question(self):
        self.current_index += 1
        self.show_question()

    def finish_quiz(self):
        # prevent double finish (important)
        if self._quiz_finished:
            return
        self._quiz_finished = True

        total = len(self.questions)
        threshold = min(PASS_SCORE, total)
        passed = self.score >= threshold

        # Write progress safely
        if self.selected_level is not None:
            # IMPORTANT: do not try to unlock beyond level 10 (some DB code might assume it)
            self.db.mark_level_result(
                module="medical",
                level=self.selected_level,
                score=self.score,
                total=total,
                passed=passed,
            )

        # Show result on screen (NO POPUP)
        if passed:
            self.question_label.setText("✅ Level Passed!\n\nYou unlocked the next level.")
        else:
            self.question_label.setText(
                f"❌ Level Failed.\n\nYou need at least {threshold} correct answers to pass."
            )

        self.feedback_label.setText("")
        self.next_btn.setEnabled(False)

        # Refresh question-level buttons (so Level 3 appears)
        self.refresh_level_buttons()

        # Inform MedicalPage so Learn buttons unlock too
        if callable(self.on_progress_changed):
            self.on_progress_changed()

    def back_to_levels(self):
        self.refresh_level_buttons()
        self.stack.setCurrentWidget(self.level_select_page)
