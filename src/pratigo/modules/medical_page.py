from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout,
)
from PyQt6.QtCore import Qt

from pratigo.database.database_manager import DatabaseManager
from pratigo.modules.medical_questions_page import MedicalQuestionsPage


class MedicalPage(QWidget):
    """
    Medical module page:
    1) Main Menu (Learn / Questions)
    2) Learn Level Select (locked/unlocked)
    3) Learn Terms (word cards from DB)
    4) Questions Page (quiz)
    """

    def __init__(self, go_back_callback, parent=None):
        super().__init__(parent)

        self.go_back_callback = go_back_callback

        self.db = DatabaseManager()
        self.db.create_tables()
        self.db.init_progress_for_module("medical")

        # Learn state
        self.current_level = None
        self.level_entries: list[dict] = []
        self.level_index = 0

        # Stacked pages
        main_layout = QVBoxLayout(self)
        self.stack = QStackedLayout()
        main_layout.addLayout(self.stack)

        self.main_menu_page = self._build_main_menu_page()
        self.learn_levels_page = self._build_learn_levels_page()
        self.level_learn_page = self._build_level_learn_page()

        self.questions_page = MedicalQuestionsPage(
            on_back=lambda: self.stack.setCurrentWidget(self.main_menu_page),
            on_progress_changed=self.on_progress_changed,
        )

        self.stack.addWidget(self.main_menu_page)     # 0
        self.stack.addWidget(self.learn_levels_page)  # 1
        self.stack.addWidget(self.level_learn_page)   # 2
        self.stack.addWidget(self.questions_page)     # 3

        self.stack.setCurrentWidget(self.main_menu_page)

    # =========================================================
    # PAGE 0: MAIN MENU
    # =========================================================
    def _build_main_menu_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        title = QLabel("Medical Module")
        f = title.font()
        f.setPointSize(18)
        f.setBold(True)
        title.setFont(f)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(
            "Practice medical English through levels.\n"
            "First, learn key terms, then test yourself with questions."
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        layout.addStretch()

        learn_button = QPushButton("Learn")
        questions_button = QPushButton("Questions")
        learn_button.setMinimumHeight(40)
        questions_button.setMinimumHeight(40)

        layout.addWidget(learn_button)
        layout.addWidget(questions_button)

        layout.addStretch()

        back_button = QPushButton("Back to Main Menu (App)")
        back_button.setMinimumHeight(35)
        layout.addWidget(back_button)

        learn_button.clicked.connect(self.open_learn_levels)
        questions_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.questions_page))
        back_button.clicked.connect(self.go_back_callback)

        return page

    # =========================================================
    # PAGE 1: LEARN LEVEL SELECT (LOCKED/UNLOCKED)
    # =========================================================
    def _build_learn_levels_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        title = QLabel("Medical – Learn Levels")
        tf = title.font()
        tf.setPointSize(16)
        tf.setBold(True)
        title.setFont(tf)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        info = QLabel("Unlocked levels are active; others are locked.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        self.learn_level_buttons: dict[int, QPushButton] = {}

        # Create buttons 1..10 once
        for lvl in range(1, 11):
            btn = QPushButton(f"Level {lvl}")
            btn.setMinimumHeight(35)
            btn.clicked.connect(lambda _, x=lvl: self.show_level_learn(x))
            layout.addWidget(btn)
            self.learn_level_buttons[lvl] = btn

        layout.addStretch()

        back_button = QPushButton("Back to Medical Menu")
        back_button.setMinimumHeight(35)
        back_button.clicked.connect(lambda: self.stack.setCurrentWidget(self.main_menu_page))
        layout.addWidget(back_button)

        return page

    def open_learn_levels(self):
        # everytime open: refresh lock states
        self.refresh_learn_level_buttons()
        self.stack.setCurrentWidget(self.learn_levels_page)

    def refresh_learn_level_buttons(self):
        available_levels = set(self.db.get_available_levels("medical"))   # words exist
        unlocked_levels = set(self.db.get_unlocked_levels("medical"))     # progress unlocked

        for lvl, btn in self.learn_level_buttons.items():
            has_words = lvl in available_levels
            is_unlocked = lvl in unlocked_levels
            enabled = has_words and is_unlocked

            btn.setEnabled(enabled)

            if enabled:
                btn.setText(f"Level {lvl} – available")
            else:
                # if no words -> locked anyway
                btn.setText(f"Level {lvl} – locked")

    # =========================================================
    # PAGE 2: LEARN TERMS (WORD CARDS)
    # =========================================================
    def _build_level_learn_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.level_title_label = QLabel("Medical – Level ? Terms")
        f = self.level_title_label.font()
        f.setPointSize(16)
        f.setBold(True)
        self.level_title_label.setFont(f)
        self.level_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.level_title_label)

        info = QLabel("Study these key terms before starting the questions.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        self.term_label = QLabel()
        tf = self.term_label.font()
        tf.setPointSize(14)
        tf.setBold(True)
        self.term_label.setFont(tf)
        self.term_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.term_label)

        self.definition_label = QLabel()
        self.definition_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.definition_label.setWordWrap(True)
        layout.addWidget(self.definition_label)

        self.example_label = QLabel()
        self.example_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.example_label.setWordWrap(True)
        layout.addWidget(self.example_label)

        self.synonyms_label = QLabel()
        self.synonyms_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.synonyms_label.setWordWrap(True)
        layout.addWidget(self.synonyms_label)

        layout.addStretch()

        nav = QHBoxLayout()
        self.prev_button = QPushButton("Previous")
        self.next_button = QPushButton("Next")
        nav.addWidget(self.prev_button)
        nav.addWidget(self.next_button)
        layout.addLayout(nav)

        self.prev_button.clicked.connect(self._show_previous)
        self.next_button.clicked.connect(self._show_next)

        back_btn = QPushButton("Back to Levels")
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(lambda: self.stack.setCurrentWidget(self.learn_levels_page))
        layout.addWidget(back_btn)

        layout.addStretch()

        return page

    def show_level_learn(self, level: int):
        self.current_level = level
        self.level_entries = self.db.get_words_for_level("medical", level)

        if not self.level_entries:
            self.level_entries = [{
                "term": "No data",
                "definition": "No terms found for this level.",
                "example": "",
                "synonyms": "",
            }]

        self.level_index = 0
        self.level_title_label.setText(f"Medical – Level {level} Terms")
        self._update_level_display()
        self.stack.setCurrentWidget(self.level_learn_page)

    def _update_level_display(self):
        entry = self.level_entries[self.level_index]
        self.term_label.setText(entry.get("term", ""))
        self.definition_label.setText(f"Definition: {entry.get('definition', '')}")
        self.example_label.setText(f"Example: {entry.get('example', '')}")
        self.synonyms_label.setText(f"Synonyms: {entry.get('synonyms', '')}")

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

    # =========================================================
    # QUIZ PROGRESS CALLBACK
    # =========================================================
    def on_progress_changed(self):
        # quiz pass olduysa DB unlock etti → Learn butonlarını güncelle
        self.refresh_learn_level_buttons()
