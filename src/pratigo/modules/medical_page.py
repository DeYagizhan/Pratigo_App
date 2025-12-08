from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedLayout
)
from PyQt6.QtCore import Qt

from pratigo.database.database_manager import DatabaseManager


class MedicalPage(QWidget):
    """
    Medical modülü için ana sayfa.
    İçinde 3 ekran var:
    1) Medical main menu (Learn / Exercise)
    2) Learn → Level seçimi (hangi level'lerde veri varsa ona göre butonlar aktif)
    3) Learn → Seçilen level için kelime kartları (VERİTABANINDAN okunuyor)
    """

    def __init__(self, go_back_callback, parent=None):
        super().__init__(parent)

        self.go_back_callback = go_back_callback

        # DB manager
        self.db_manager = DatabaseManager()

        # Bu module için mevcut level'leri DB'den al
        self.available_levels = self.db_manager.get_available_levels("medical")
        # print(self.available_levels)  # istersen debug için açabilirsin

        # Seçili level ve entries
        self.current_level = None
        self.level_entries: list[dict] = []
        self.level_index = 0

        # Ana layout (dış çerçeve)
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

        # Sayfalar arası geçiş için stack
        self.stack = QStackedLayout()
        main_layout.addLayout(self.stack)

        # Sayfaları oluştur
        self.main_menu_page = self._build_main_menu_page()
        self.learn_levels_page = self._build_learn_levels_page()
        self.level_learn_page = self._build_level_learn_page()  # generic level sayfası

        # Stack içine sayfaları ekle
        self.stack.addWidget(self.main_menu_page)      # index 0
        self.stack.addWidget(self.learn_levels_page)   # index 1
        self.stack.addWidget(self.level_learn_page)    # index 2

        # Başlangıç: Medical ana menü
        self.stack.setCurrentWidget(self.main_menu_page)

    # =========================
    # 1) MEDICAL ANA MENÜ SAYFASI
    # =========================
    def _build_main_menu_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout()
        page.setLayout(layout)

        title = QLabel("Medical Module")
        title_font = title.font()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(
            "Practice medical English through levels.\n"
            "First, learn key terms, then test yourself with exercises."
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        layout.addStretch()

        # Learn ve Exercise butonları
        learn_button = QPushButton("Learn")
        exercise_button = QPushButton("Exercise (coming soon)")

        learn_button.setMinimumHeight(40)
        exercise_button.setMinimumHeight(40)

        layout.addWidget(learn_button)
        layout.addWidget(exercise_button)

        layout.addStretch()

        # Ana uygulama menüsüne geri dön
        back_button = QPushButton("Back to Main Menu (App)")
        back_button.setMinimumHeight(35)

        layout.addWidget(back_button)

        # Sinyaller
        learn_button.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.learn_levels_page)
        )
        exercise_button.clicked.connect(self._show_exercise_placeholder)
        back_button.clicked.connect(self.go_back_callback)

        return page

    def _show_exercise_placeholder(self):
        print("Exercise screen will be implemented later.")

    # =========================
    # 2) LEARN → LEVEL SEÇİM SAYFASI (DİNAMİK)
    # =========================
    def _build_learn_levels_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout()
        page.setLayout(layout)

        title = QLabel("Medical – Learn Levels")
        title_font = title.font()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        info = QLabel(
            "Choose a level to study.\n"
            "Levels with available content are active; others are locked."
        )
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        # 1..10 arası level butonları
        for i in range(1, 11):
            if i in self.available_levels:
                text = f"Level {i} – available"
                enabled = True
            else:
                text = f"Level {i} (locked / no content yet)"
                enabled = False

            btn = QPushButton(text)
            btn.setMinimumHeight(35)
            btn.setEnabled(enabled)
            layout.addWidget(btn)

            if enabled:
                # i'yi lambda içinde yakalamak için default arg kullanıyoruz
                btn.clicked.connect(lambda _, lvl=i: self.show_level_learn(lvl))

        layout.addStretch()

        # Geri butonu
        back_button = QPushButton("Back to Medical Menu")
        back_button.setMinimumHeight(35)
        layout.addWidget(back_button)

        back_button.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.main_menu_page)
        )

        return page

    # =========================
    # 3) LEARN → SEÇİLEN LEVEL İÇİN KELİME KARTLARI (GENERIC)
    # =========================
    def _build_level_learn_page(self) -> QWidget:
        """
        Seçilen level için kelime kartı ekranı.
        Veriyi SQLite veritabanındaki words tablosundan okur.
        """
        page = QWidget()
        layout = QVBoxLayout()
        page.setLayout(layout)

        # Başlık (level'e göre güncellenecek)
        self.level_title_label = QLabel("Medical – Level ? Terms")
        title_font = self.level_title_label.font()
        title_font.setPointSize(16)
        title_font.setBold(True)
        self.level_title_label.setFont(title_font)
        self.level_title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.level_title_label)

        info = QLabel("Study these key terms before starting the exercises.")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        # Term label
        self.term_label = QLabel()
        term_font = self.term_label.font()
        term_font.setPointSize(14)
        term_font.setBold(True)
        self.term_label.setFont(term_font)
        self.term_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.term_label)

        # Definition
        self.definition_label = QLabel()
        self.definition_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.definition_label.setWordWrap(True)
        layout.addWidget(self.definition_label)

        # Example
        self.example_label = QLabel()
        self.example_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.example_label.setWordWrap(True)
        layout.addWidget(self.example_label)

        # Synonyms
        self.synonyms_label = QLabel()
        self.synonyms_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.synonyms_label.setWordWrap(True)
        layout.addWidget(self.synonyms_label)

        layout.addStretch()

        # Prev / Next butonları
        nav_layout = QHBoxLayout()
        self.prev_button = QPushButton("Previous")
        self.next_button = QPushButton("Next")

        nav_layout.addWidget(self.prev_button)
        nav_layout.addWidget(self.next_button)
        layout.addLayout(nav_layout)

        self.prev_button.clicked.connect(self._show_previous_level)
        self.next_button.clicked.connect(self._show_next_level)

        # Geri butonu (Level seçimine)
        back_button = QPushButton("Back to Levels")
        back_button.setMinimumHeight(35)
        back_button.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.learn_levels_page)
        )
        layout.addWidget(back_button)

        layout.addStretch()

        return page

    # ------- Level yükleme ve navigasyon fonksiyonları -------

    def show_level_learn(self, level: int):
        """Belirli bir level için veriyi yükleyip level kart ekranına geçer."""
        self.current_level = level
        self._load_level_terms(level)
        self._update_level_display()
        self.stack.setCurrentWidget(self.level_learn_page)

    def _load_level_terms(self, level: int):
        """Veritabanından ilgili level için kelimeleri çeker."""
        self.level_entries = self.db_manager.get_words_for_level("medical", level)

        if not self.level_entries:
            self.level_entries = [
                {
                    "term": "No data",
                    "definition": "No terms loaded for this level. Please check the database.",
                    "example": "",
                    "synonyms": ""
                }
            ]

        self.level_index = 0

        # Başlığı güncelle
        self.level_title_label.setText(f"Medical – Level {level} Terms")

    def _update_level_display(self):
        """Şu anki index'teki kelimeyi ekrana basar."""
        if not self.level_entries:
            return

        entry = self.level_entries[self.level_index]

        self.term_label.setText(entry.get("term", ""))
        self.definition_label.setText(f"Definition: {entry.get('definition', '')}")
        self.example_label.setText(f"Example: {entry.get('example', '')}")
        self.synonyms_label.setText(f"Synonyms: {entry.get('synonyms', '')}")

        # Buton aktifliği
        self.prev_button.setEnabled(self.level_index > 0)
        self.next_button.setEnabled(self.level_index < len(self.level_entries) - 1)

    def _show_previous_level(self):
        if self.level_index > 0:
            self.level_index -= 1
            self._update_level_display()

    def _show_next_level(self):
        if self.level_index < len(self.level_entries) - 1:
            self.level_index += 1
            self._update_level_display()
