import inspect

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout,
)
from PyQt6.QtCore import Qt

from pratigo.modules.questions_page import QuestionsPage


class BaseModulePage(QWidget):
    """
    BaseModulePage (Pattern-Based / Reusable UI Skeleton)

    Why we created this:
    - Medical / Law / Technical Services pages had ~80% identical UI logic.
    - To avoid copy-paste, we use a single reusable "module page template".
    - Each module becomes a configuration of the same pattern:
        - module_key (DB module)
        - title/subtitle texts (UI)
        - optional display title mapping

    This structure supports our thesis requirement: "Pattern-Based application".
    In simple terms: same pattern, different content.

    Team note:
    - Keeping code readable for presentation is intentional.
    - We keep comments and clear method names for explanation during demo.
    """

    def __init__(
        self,
        db,
        module_key: str,
        module_display_name: str,
        subtitle_text: str,
        go_back_callback,
        audio=None,  # ✅ NEW (optional): AudioManager
        open_settings_callback=None,  # ✅ NEW: Settings navigation (global)
        parent=None,
    ):
        super().__init__(parent)
        self.db = db
        self.module_key = module_key
        self.module_display_name = module_display_name
        self.subtitle_text = subtitle_text
        self.go_back_callback = go_back_callback
        self.audio = audio  # ✅ NEW
        self.open_settings_callback = open_settings_callback  # ✅ NEW

        # Learn state
        self.current_level = None
        self.level_entries: list[dict] = []
        self.level_index = 0

        # Stacked pages (simple in-module navigation)
        main_layout = QVBoxLayout(self)
        self.stack = QStackedLayout()
        main_layout.addLayout(self.stack)

        # Pages
        self.main_menu_page = self._build_main_menu_page()
        self.learn_levels_page = self._build_learn_levels_page()
        self.level_learn_page = self._build_level_learn_page()

        # Generic Questions Page (module parameter decides which content to load)
        # ✅ IMPORTANT:
        # QuestionsPage signature may differ between versions.
        # We pass open_settings_callback ONLY if it exists in the signature
        # to avoid TypeError / breaking changes.
        qp_kwargs = dict(
            db=self.db,
            module=self.module_key,
            on_back=lambda: self.stack.setCurrentWidget(self.main_menu_page),
            on_progress_changed=self.on_progress_changed,
            audio=self.audio,
        )

        if self.open_settings_callback is not None:
            try:
                sig = inspect.signature(QuestionsPage.__init__)
                if "open_settings_callback" in sig.parameters:
                    qp_kwargs["open_settings_callback"] = self._open_settings
            except Exception:
                # If inspect fails for any reason, we simply do not pass it.
                pass

        self.questions_page = QuestionsPage(**qp_kwargs)

        self.stack.addWidget(self.main_menu_page)     # 0
        self.stack.addWidget(self.learn_levels_page)  # 1
        self.stack.addWidget(self.level_learn_page)   # 2
        self.stack.addWidget(self.questions_page)     # 3

        self.stack.setCurrentWidget(self.main_menu_page)

    # ✅ tiny helper (safe)
    def _click(self):
        if self.audio:
            self.audio.play_click()

    # ✅ NEW: global settings opener (safe)
    def _open_settings(self):
        self._click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    # ✅ NEW: small UI helper - settings button row (non-invasive)
    def _add_settings_button_row(self, layout: QVBoxLayout):
        """
        Adds a simple top row with a Settings button aligned right.
        Does NOT change navigation logic, only adds accessibility.
        """
        row = QHBoxLayout()
        row.addStretch()

        btn = QPushButton("⚙ Settings")
        btn.setMinimumHeight(32)
        btn.clicked.connect(self._open_settings)

        row.addWidget(btn)
        layout.addLayout(row)

    # =========================================================
    # PAGE 0: MAIN MENU
    # =========================================================
    def _build_main_menu_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        # ✅ Settings accessible here too
        self._add_settings_button_row(layout)

        title = QLabel(f"{self.module_display_name} Module")
        f = title.font()
        f.setPointSize(18)
        f.setBold(True)
        title.setFont(f)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(self.subtitle_text)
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

        # ✅ click sound on non-quiz buttons
        learn_button.clicked.connect(lambda: (self._click(), self.open_learn_levels()))
        questions_button.clicked.connect(lambda: (self._click(), self.stack.setCurrentWidget(self.questions_page)))
        back_button.clicked.connect(lambda: (self._click(), self.go_back_callback()))

        return page

    # =========================================================
    # PAGE 1: LEARN LEVEL SELECT (LOCKED/UNLOCKED)
    # =========================================================
    def _build_learn_levels_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        # ✅ Settings accessible here too
        self._add_settings_button_row(layout)

        title = QLabel(f"{self.module_display_name} – Learn Levels")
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

        for lvl in range(1, 11):
            btn = QPushButton(f"Level {lvl}")
            btn.setMinimumHeight(35)
            # NOTE: Level buttons are also not quiz options -> click is OK
            btn.clicked.connect(lambda _, x=lvl: (self._click(), self.show_level_learn(x)))
            layout.addWidget(btn)
            self.learn_level_buttons[lvl] = btn

        layout.addStretch()

        back_button = QPushButton(f"Back to {self.module_display_name} Menu")
        back_button.setMinimumHeight(35)
        back_button.clicked.connect(lambda: (self._click(), self.stack.setCurrentWidget(self.main_menu_page)))
        layout.addWidget(back_button)

        return page

    def open_learn_levels(self):
        self.refresh_learn_level_buttons()
        self.stack.setCurrentWidget(self.learn_levels_page)

    def refresh_learn_level_buttons(self):
        """
        Pattern logic:
        - A level is clickable in Learn only if:
            1) level has words in DB
            2) level is unlocked in progress table
        """
        available_levels = set(self.db.get_available_levels(self.module_key))
        unlocked_levels = set(self.db.get_unlocked_levels(self.module_key))

        for lvl, btn in self.learn_level_buttons.items():
            has_words = lvl in available_levels
            is_unlocked = lvl in unlocked_levels
            enabled = has_words and is_unlocked

            btn.setEnabled(enabled)
            btn.setText(f"Level {lvl} – available" if enabled else f"Level {lvl} – locked")

    # =========================================================
    # PAGE 2: LEARN TERMS (WORD CARDS)
    # =========================================================
    def _build_level_learn_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        # ✅ Settings accessible here too
        self._add_settings_button_row(layout)

        self.level_title_label = QLabel(f"{self.module_display_name} – Level ? Terms")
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

        self.prev_button.clicked.connect(lambda: (self._click(), self._show_previous()))
        self.next_button.clicked.connect(lambda: (self._click(), self._show_next()))

        back_btn = QPushButton("Back to Levels")
        back_btn.setMinimumHeight(35)
        back_btn.clicked.connect(lambda: (self._click(), self.stack.setCurrentWidget(self.learn_levels_page)))
        layout.addWidget(back_btn)

        layout.addStretch()
        return page

    def show_level_learn(self, level: int):
        self.current_level = level
        self.level_entries = self.db.get_words_for_level(self.module_key, level)

        if not self.level_entries:
            # This should not happen if the button enabling logic is correct,
            # but we keep it safe for robustness.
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
        # When user passes a level in QuestionsPage, unlocks may change.
        self.refresh_learn_level_buttons()
