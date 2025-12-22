from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar,
    QFrame,
)
from PyQt6.QtCore import Qt


class ProfilePage(QWidget):
    """
    Profile Dashboard (enhanced)
    - Overall + per-module progress
    - Best Performance shown as:
        1) Weighted (sum best_score / sum total_questions)
        2) Peak (max single-level best_score/total_questions)
    - Terms stats using words table:
        total terms, unlocked terms, completed terms
    """

    MODULES = [
        ("medical", "Medical"),
        ("law", "Law"),
        ("technical_services", "Technical Services"),
    ]

    def __init__(self, db, on_back, audio=None, open_settings_callback=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.on_back = on_back
        self.audio = audio
        self.open_settings_callback = open_settings_callback

        self.max_level = 10

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        # -----------------------------
        # Header (Back | Title | Settings)
        # -----------------------------
        header = QHBoxLayout()
        header.setSpacing(10)

        self.btn_back = QPushButton("Back")
        self.btn_back.setMinimumHeight(36)
        self.btn_back.clicked.connect(self._back)
        header.addWidget(self.btn_back, alignment=Qt.AlignmentFlag.AlignLeft)

        self.lbl_title = QLabel("Profile")
        f = self.lbl_title.font()
        f.setPointSize(18)
        f.setBold(True)
        self.lbl_title.setFont(f)
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(self.lbl_title, stretch=1)

        self.btn_settings = QPushButton("⚙ Settings")
        self.btn_settings.setMinimumHeight(36)
        self.btn_settings.clicked.connect(self._open_settings)
        header.addWidget(self.btn_settings, alignment=Qt.AlignmentFlag.AlignRight)

        root.addLayout(header)

        # Divider
        root.addWidget(self._divider())

        # -----------------------------
        # Overall Summary
        # -----------------------------
        self.lbl_overall = QLabel("")
        self.lbl_overall.setWordWrap(True)
        self.lbl_overall.setAlignment(Qt.AlignmentFlag.AlignLeft)
        root.addWidget(self.lbl_overall)

        self.overall_bar = QProgressBar()
        self.overall_bar.setMinimumHeight(18)
        self.overall_bar.setRange(0, 100)
        self._style_progressbar(self.overall_bar)
        root.addWidget(self.overall_bar)

        root.addWidget(self._divider())

        # -----------------------------
        # Module Blocks
        # -----------------------------
        self.module_blocks = {}
        for key, display in self.MODULES:
            block = self._create_module_block(module_key=key, display_name=display)
            self.module_blocks[key] = block
            root.addWidget(block["container"])

        root.addStretch()

        self.refresh_stats()

    # -----------------------------
    # UI helpers
    # -----------------------------
    def _divider(self):
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        return line

    def _style_progressbar(self, bar: QProgressBar):
        bar.setTextVisible(False)
        bar.setStyleSheet(
            """
            QProgressBar {
                border: 1px solid rgba(255,255,255,40);
                border-radius: 8px;
                background: rgba(255,255,255,12);
            }
            QProgressBar::chunk {
                border-radius: 8px;
            }
            """
        )

    def _create_module_block(self, module_key: str, display_name: str):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        title = QLabel(display_name)
        f = title.font()
        f.setPointSize(13)
        f.setBold(True)
        title.setFont(f)

        meta = QLabel("")
        meta.setWordWrap(True)

        bar = QProgressBar()
        bar.setMinimumHeight(16)
        bar.setRange(0, 100)
        self._style_progressbar(bar)

        layout.addWidget(title)
        layout.addWidget(meta)
        layout.addWidget(bar)

        container.setStyleSheet(
            """
            QWidget {
                border: 1px solid rgba(255,255,255,25);
                border-radius: 12px;
                background: rgba(255,255,255,6);
            }
            """
        )

        return {"container": container, "meta": meta, "bar": bar}

    # -----------------------------
    # Navigation
    # -----------------------------
    def _back(self):
        if self.audio:
            self.audio.play_click()
        self.on_back()

    def _open_settings(self):
        if self.audio:
            self.audio.play_click()
        if callable(self.open_settings_callback):
            self.open_settings_callback()

    # -----------------------------
    # Refresh on show
    # -----------------------------
    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_stats()

    # -----------------------------
    # Data + render
    # -----------------------------
    def refresh_stats(self):
        try:
            overall = self._get_overall_stats()
            self._render_overall(overall)

            for module_key, _display in self.MODULES:
                stats = self._get_module_stats(module_key)
                self._render_module(module_key, stats)

        except Exception as e:
            self.lbl_overall.setText(f"Profile stats could not be loaded.\nError: {e}")

    def _get_terms_stats(self, module: str) -> dict:
        """
        words table columns:
          module, level, term, definition, example, synonyms

        Returns:
          total_terms,
          unlocked_terms,
          completed_terms
        """
        conn = self.db.connect()
        cur = conn.cursor()

        # Total terms in module
        total_terms = cur.execute(
            "SELECT COUNT(*) FROM words WHERE module = ?;",
            (module,),
        ).fetchone()[0]

        # Unlocked levels
        unlocked_levels = cur.execute(
            "SELECT level FROM user_progress WHERE module = ? AND is_unlocked = 1;",
            (module,),
        ).fetchall()
        unlocked_levels = [r[0] for r in unlocked_levels]

        # Completed levels
        completed_levels = cur.execute(
            "SELECT level FROM user_progress WHERE module = ? AND is_completed = 1;",
            (module,),
        ).fetchall()
        completed_levels = [r[0] for r in completed_levels]

        unlocked_terms = 0
        completed_terms = 0

        if unlocked_levels:
            placeholders = ",".join(["?"] * len(unlocked_levels))
            unlocked_terms = cur.execute(
                f"SELECT COUNT(*) FROM words WHERE module = ? AND level IN ({placeholders});",
                (module, *unlocked_levels),
            ).fetchone()[0]

        if completed_levels:
            placeholders = ",".join(["?"] * len(completed_levels))
            completed_terms = cur.execute(
                f"SELECT COUNT(*) FROM words WHERE module = ? AND level IN ({placeholders});",
                (module, *completed_levels),
            ).fetchone()[0]

        return {
            "total_terms": int(total_terms),
            "unlocked_terms": int(unlocked_terms),
            "completed_terms": int(completed_terms),
        }

    def _get_performance_stats(self, module: str) -> dict:
        """
        Performance is based on user_progress:
          best_score, total_questions

        Returns:
          weighted_pct = SUM(best_score)/SUM(total_questions)
          peak_pct = MAX(best_score/total_questions) among attempted levels
          attempted_levels = count where total_questions > 0
        """
        conn = self.db.connect()
        cur = conn.cursor()

        attempted_levels = cur.execute(
            """
            SELECT COUNT(*)
            FROM user_progress
            WHERE module = ? AND total_questions > 0;
            """,
            (module,),
        ).fetchone()[0]

        row = cur.execute(
            """
            SELECT
                COALESCE(SUM(best_score), 0),
                COALESCE(SUM(total_questions), 0)
            FROM user_progress
            WHERE module = ? AND total_questions > 0;
            """,
            (module,),
        ).fetchone()
        score_sum = int(row[0] or 0)
        total_sum = int(row[1] or 0)

        weighted_pct = int(round((score_sum / total_sum) * 100)) if total_sum > 0 else 0

        # Peak single level
        peak_row = cur.execute(
            """
            SELECT COALESCE(MAX(ROUND(best_score * 100.0 / total_questions)), 0)
            FROM user_progress
            WHERE module = ? AND total_questions > 0;
            """,
            (module,),
        ).fetchone()
        peak_pct = int(peak_row[0] or 0)

        return {
            "attempted_levels": int(attempted_levels),
            "weighted_pct": int(weighted_pct),
            "peak_pct": int(peak_pct),
            "score_sum": int(score_sum),
            "total_sum": int(total_sum),
        }

    def _get_module_stats(self, module: str) -> dict:
        conn = self.db.connect()
        cur = conn.cursor()

        unlocked_count = cur.execute(
            "SELECT COUNT(*) FROM user_progress WHERE module = ? AND is_unlocked = 1;",
            (module,),
        ).fetchone()[0]

        completed_count = cur.execute(
            "SELECT COUNT(*) FROM user_progress WHERE module = ? AND is_completed = 1;",
            (module,),
        ).fetchone()[0]

        perf = self._get_performance_stats(module)
        terms = self._get_terms_stats(module)

        return {
            "unlocked": int(unlocked_count),
            "completed": int(completed_count),
            **perf,
            **terms,
        }

    def _get_overall_stats(self) -> dict:
        totals = {
            "unlocked": 0,
            "completed": 0,
            "attempted_levels": 0,
            "score_sum": 0,
            "total_sum": 0,
            "total_terms": 0,
            "unlocked_terms": 0,
            "completed_terms": 0,
            "peak_pct": 0,  # peak across all modules (max)
        }

        for module_key, _ in self.MODULES:
            s = self._get_module_stats(module_key)
            totals["unlocked"] += s["unlocked"]
            totals["completed"] += s["completed"]
            totals["attempted_levels"] += s["attempted_levels"]
            totals["score_sum"] += s["score_sum"]
            totals["total_sum"] += s["total_sum"]
            totals["total_terms"] += s["total_terms"]
            totals["unlocked_terms"] += s["unlocked_terms"]
            totals["completed_terms"] += s["completed_terms"]
            totals["peak_pct"] = max(totals["peak_pct"], s["peak_pct"])

        totals["weighted_pct"] = int(round((totals["score_sum"] / totals["total_sum"]) * 100)) if totals["total_sum"] > 0 else 0
        return totals

    def _render_overall(self, s: dict):
        total_possible = self.max_level * len(self.MODULES)
        completion_pct = int(round((s["completed"] / total_possible) * 100)) if total_possible > 0 else 0

        self.lbl_overall.setText(
            "Overall Progress\n"
            f"• Completed Levels: {s['completed']} / {total_possible}\n"
            f"• Unlocked Levels: {s['unlocked']} / {total_possible}\n"
            f"• Attempted Levels: {s['attempted_levels']}\n"
            f"• Best Performance (Weighted): {s['weighted_pct']}%\n"
            f"• Best Performance (Peak): {s['peak_pct']}%\n"
            f"• Terms: {s['completed_terms']} completed / {s['unlocked_terms']} unlocked / {s['total_terms']} total"
        )

        self.overall_bar.setValue(completion_pct)

    def _render_module(self, module_key: str, s: dict):
        block = self.module_blocks.get(module_key)
        if not block:
            return

        pct = int(round((s["completed"] / self.max_level) * 100)) if self.max_level > 0 else 0
        block["bar"].setValue(pct)

        block["meta"].setText(
            f"• Levels completed: {s['completed']} / {self.max_level}\n"
            f"• Levels unlocked: {s['unlocked']} / {self.max_level}\n"
            f"• Attempted Levels: {s['attempted_levels']}\n"
            f"• Best Performance (Weighted): {s['weighted_pct']}%\n"
            f"• Best Performance (Peak): {s['peak_pct']}%\n"
            f"• Terms: {s['completed_terms']} completed / {s['unlocked_terms']} unlocked / {s['total_terms']} total"
        )
