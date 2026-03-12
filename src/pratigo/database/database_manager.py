"""SQLite-backed data access layer for the Pratigo app."""

import sqlite3
import csv
from pathlib import Path

from pratigo.core.constants import MAX_LEVELS

CURRENT_FILE = Path(__file__).resolve()
DB_DIR = CURRENT_FILE.parent
DB_PATH = DB_DIR / "pratigo.db"


class DatabaseManager:
    """Simple SQLite wrapper for schema and data access."""

    def __init__(self, db_path: Path | None = None):
        """Create the manager using a default or provided database path."""
        self.db_path = Path(db_path) if db_path else DB_PATH
        self.connection: sqlite3.Connection | None = None
        self._force_unlock_all_levels: bool = False

    def set_force_unlock_all_levels(self, enabled: bool) -> None:
        """Temporarily force all levels unlocked for this runtime only."""
        self._force_unlock_all_levels = bool(enabled)

    # ------------------------
    # Connection
    # ------------------------
    def connect(self) -> sqlite3.Connection:
        """Return a cached SQLite connection, creating it if needed."""
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path)
        return self.connection

    def close(self):
        """Close any open database connection."""
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    # ------------------------
    # Tables + Migration
    # ------------------------
    def create_tables(self):
        """Create base tables if they do not exist."""
        conn = self.connect()
        cur = conn.cursor()

        # ---- WORDS ----
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,
                level INTEGER NOT NULL,
                term TEXT NOT NULL,
                definition TEXT,
                example TEXT,
                synonyms TEXT
            );
            """
        )

        # ---- QUESTIONS ----
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,
                level INTEGER NOT NULL,
                question_type TEXT NOT NULL,

                question TEXT,
                option_a TEXT,
                option_b TEXT,
                option_c TEXT,
                option_d TEXT,
                correct_option TEXT,

                sentence_with_gap TEXT,
                option_1to6 TEXT,
                correct_answer TEXT,

                dialogue TEXT,
                statement TEXT,

                explanation TEXT
            );
            """
        )

        # ---- PROGRESS (LOCK SYSTEM) ----
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,
                level INTEGER NOT NULL,
                is_unlocked INTEGER NOT NULL DEFAULT 0,
                is_completed INTEGER NOT NULL DEFAULT 0,
                best_score INTEGER NOT NULL DEFAULT 0,
                total_questions INTEGER NOT NULL DEFAULT 0,
                UNIQUE(module, level)
            );
            """
        )

        conn.commit()

        # ---- MIGRATION: add missing user_progress columns ----
        self._ensure_user_progress_columns()

    def ensure_schema_migrations(self):
        """Apply lightweight migrations so older DBs do not crash."""
        self.create_tables()
        self._ensure_user_progress_columns()

    def _ensure_user_progress_columns(self):
        """Add missing user_progress columns for backward compatibility."""
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("PRAGMA table_info(user_progress);")
        cols = {row[1] for row in cur.fetchall()}

        if "best_score" not in cols:
            cur.execute("ALTER TABLE user_progress ADD COLUMN best_score INTEGER NOT NULL DEFAULT 0;")
        if "total_questions" not in cols:
            cur.execute("ALTER TABLE user_progress ADD COLUMN total_questions INTEGER NOT NULL DEFAULT 0;")
        if "is_completed" not in cols:
            cur.execute("ALTER TABLE user_progress ADD COLUMN is_completed INTEGER NOT NULL DEFAULT 0;")
        if "is_unlocked" not in cols:
            cur.execute("ALTER TABLE user_progress ADD COLUMN is_unlocked INTEGER NOT NULL DEFAULT 0;")

        conn.commit()

    # ------------------------
    # COUNT HELPERS
    # ------------------------
    def count_questions(self, module: str) -> int:
        """Return the number of questions for a module."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM questions WHERE module = ?;", (module,))
        return int(cur.fetchone()[0])

    def count_words(self, module: str) -> int:
        """Return the number of words for a module."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM words WHERE module = ?;", (module,))
        return int(cur.fetchone()[0])

    def count_questions_by_type(self, module: str, question_type: str) -> int:
        """Return the number of questions for a module and canonical question type."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(*)
            FROM questions
            WHERE module = ?
              AND LOWER(TRIM(question_type)) = LOWER(TRIM(?));
            """,
            (module, question_type),
        )
        return int(cur.fetchone()[0])

    # ------------------------
    # LEVEL CONTENT EXISTS (NEW, FAST)
    # ------------------------
    def has_words_for_level(self, module: str, level: int) -> bool:
        """Return True if words exist for a given module and level."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        row = cur.execute(
            """
            SELECT 1
            FROM words
            WHERE module = ? AND level = ?
            LIMIT 1;
            """,
            (module, level),
        ).fetchone()
        return row is not None

    def has_questions_for_level(self, module: str, level: int) -> bool:
        """Return True if questions exist for a given module and level."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        row = cur.execute(
            """
            SELECT 1
            FROM questions
            WHERE module = ? AND level = ?
            LIMIT 1;
            """,
            (module, level),
        ).fetchone()
        return row is not None

    # ------------------------
    # DELETE HELPERS (NEW)
    # ------------------------
    def delete_words(self, module: str):
        """Delete all words for a module."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("DELETE FROM words WHERE module = ?;", (module,))
        conn.commit()

    def delete_questions(self, module: str):
        """Delete all questions for a module."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()
        cur.execute("DELETE FROM questions WHERE module = ?;", (module,))
        conn.commit()

    # ------------------------
    # INSERT HELPERS
    # ------------------------
    def insert_word(
        self,
        module: str,
        level: int,
        term: str,
        definition: str = "",
        example: str = "",
        synonyms: str = "",
    ):
        """Insert a single word row."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        cur.execute(
            """
            INSERT INTO words (module, level, term, definition, example, synonyms)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (module, level, term, definition, example, synonyms),
        )
        conn.commit()

    def insert_question(
        self,
        module: str,
        level: int,
        question_type: str,
        question: str | None = None,
        option_a: str | None = None,
        option_b: str | None = None,
        option_c: str | None = None,
        option_d: str | None = None,
        correct_option: str | None = None,
        sentence_with_gap: str | None = None,
        option_1to6: str | None = None,
        correct_answer: str | None = None,
        dialogue: str | None = None,
        statement: str | None = None,
        explanation: str | None = None,
    ):
        """Insert a single question row."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        cur.execute(
            """
            INSERT INTO questions (
                module, level, question_type,
                question, option_a, option_b, option_c, option_d, correct_option,
                sentence_with_gap, option_1to6, correct_answer,
                dialogue, statement,
                explanation
            )
            VALUES (?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?);
            """,
            (
                module, level, question_type,
                question, option_a, option_b, option_c, option_d, correct_option,
                sentence_with_gap, option_1to6, correct_answer,
                dialogue, statement,
                explanation
            ),
        )
        conn.commit()

    # ------------------------
    # PROGRESS HELPERS
    # ------------------------
    def init_progress_for_module(self, module: str, max_level: int = MAX_LEVELS):
        """Initialize progress rows for a module."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        for lvl in range(1, max_level + 1):
            cur.execute(
                """
                INSERT OR IGNORE INTO user_progress (module, level, is_unlocked)
                VALUES (?, ?, ?);
                """,
                (module, lvl, 1 if lvl == 1 else 0),
            )

        conn.commit()


    def get_unlocked_levels(self, module: str) -> list[int]:
        """Return unlocked levels for a module."""
        if self._force_unlock_all_levels:
            return list(range(1, MAX_LEVELS + 1))

        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        rows = cur.execute(
            """
            SELECT level
            FROM user_progress
            WHERE module = ? AND is_unlocked = 1
            ORDER BY level ASC;
            """,
            (module,),
        ).fetchall()

        return [r[0] for r in rows]

    def get_max_unlocked_level(self, module: str) -> int:
        """Return the highest unlocked level for a module."""
        if self._force_unlock_all_levels:
            return MAX_LEVELS

        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        row = cur.execute(
            """
            SELECT COALESCE(MAX(level), 1)
            FROM user_progress
            WHERE module = ? AND is_unlocked = 1;
            """,
            (module,),
        ).fetchone()

        try:
            return int(row[0]) if row and row[0] is not None else 1
        except Exception:
            return 1

    def mark_level_result(
        self,
        module: str,
        level: int,
        score: int,
        total: int,
        passed: bool,
        max_level: int = MAX_LEVELS
    ):
        """Persist the result for a level and unlock the next if passed."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        cur.execute(
            """
            INSERT OR IGNORE INTO user_progress (module, level, is_unlocked)
            VALUES (?, ?, 1);
            """,
            (module, level),
        )

        cur.execute(
            """
            UPDATE user_progress
            SET best_score = CASE WHEN best_score < ? THEN ? ELSE best_score END,
                total_questions = ?
            WHERE module = ? AND level = ?;
            """,
            (score, score, total, module, level),
        )

        if passed:
            cur.execute(
                """
                UPDATE user_progress
                SET is_completed = 1
                WHERE module = ? AND level = ?;
                """,
                (module, level),
            )

            next_level = level + 1
            if next_level <= max_level:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO user_progress (module, level, is_unlocked)
                    VALUES (?, ?, 0);
                    """,
                    (module, next_level),
                )
                cur.execute(
                    """
                    UPDATE user_progress
                    SET is_unlocked = 1
                    WHERE module = ? AND level = ?;
                    """,
                    (module, next_level),
                )

        conn.commit()

    # ------------------------
    # QUESTIONS FETCH
    # ------------------------
    def get_questions_for_level(self, module: str, level: int) -> list[dict]:
        """Fetch questions for a module and level as dicts."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        rows = cur.execute(
            """
            SELECT
            id,
            question_type,
            question, option_a, option_b, option_c, option_d, correct_option,
            sentence_with_gap, option_1to6, correct_answer,
            dialogue, statement,
            explanation
            FROM questions
            WHERE module = ? AND level = ?
            ORDER BY id ASC;
            """,
            (module, level),
        ).fetchall()

        out = []
        for r in rows:
            out.append(
                {
                    "id": r[0],
                    "question_type": r[1],
                    "question": r[2],
                    "option_a": r[3],
                    "option_b": r[4],
                    "option_c": r[5],
                    "option_d": r[6],
                    "correct_option": r[7],
                    "sentence_with_gap": r[8],
                    "option_1to6": r[9],
                    "correct_answer": r[10],
                    "dialogue": r[11],
                    "statement": r[12],
                    "explanation": r[13],
                }
            )
        return out

    # ------------------------
    # WORDS HELPERS
    # ------------------------
    def get_words_for_level(self, module: str, level: int) -> list[dict]:
        """Fetch words for a module and level as dicts."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        rows = cur.execute(
            """
            SELECT term, definition, example, synonyms
            FROM words
            WHERE module = ? AND level = ?
            ORDER BY id ASC;
            """,
            (module, level),
        ).fetchall()

        return [{"term": a, "definition": b, "example": c, "synonyms": d} for (a, b, c, d) in rows]

    def get_available_levels(self, module: str) -> list[int]:
        """Return distinct levels available for a module."""
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        rows = cur.execute(
            """
            SELECT DISTINCT level
            FROM words
            WHERE module = ?
            ORDER BY level ASC;
            """,
            (module,),
        ).fetchall()

        return [r[0] for r in rows]

    def _detect_csv_delimiter(self, sample: str) -> str:
        """Detect comma/semicolon CSV delimiters with safe fallback."""
        if not sample:
            return ","

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
            delimiter = dialect.delimiter
            if delimiter in {",", ";"}:
                return delimiter
        except csv.Error:
            pass

        first_line = sample.splitlines()[0] if sample else ""
        return ";" if first_line.count(";") > first_line.count(",") else ","

    def _read_csv_rows(self, csv_path: Path) -> list[dict]:
        """Read CSV rows with delimiter detection and conservative encoding fallbacks."""
        encodings = ("utf-8-sig", "cp1252", "latin-1")
        for encoding in encodings:
            try:
                with csv_path.open("r", encoding=encoding, newline="") as f:
                    sample = f.read(4096)
                    f.seek(0)
                    reader = csv.DictReader(f, delimiter=self._detect_csv_delimiter(sample))
                    return [row for row in reader]
            except UnicodeDecodeError:
                continue

        # Final fallback: replace undecodable bytes instead of crashing startup.
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            sample = f.read(4096)
            f.seek(0)
            reader = csv.DictReader(f, delimiter=self._detect_csv_delimiter(sample))
            return [row for row in reader]

    def _canonical_question_type(self, raw_qtype: str | None, fallback: str) -> str:
        """Map variants to canonical internal question-type keys."""
        mapping = {
            "multiple choice": "mcq",
            "multiple_choice": "mcq",
            "mcq": "mcq",
            "fill-in-the-blank": "fill_blank",
            "fill_in_the_blank": "fill_blank",
            "fill blank": "fill_blank",
            "fill_blank": "fill_blank",
            "word bank gap": "word_bank_gap",
            "word_bank_gap": "word_bank_gap",
            "dialogue mcq": "dialogue_mcq",
            "dialogue_mcq": "dialogue_mcq",
            "true/false": "tf",
            "true_false": "tf",
            "tf": "tf",
        }

        fallback_raw = (fallback or "").strip().lower()
        fallback_key = mapping.get(fallback_raw, fallback_raw)

        qtype_raw = (raw_qtype or "").strip().lower()
        if not qtype_raw:
            return fallback_key

        return mapping.get(qtype_raw, fallback_key or qtype_raw)

    # ------------------------
    # IMPORT HELPERS (BOOTSTRAP NEEDS THESE)
    # ------------------------
    def import_words_from_csv(self, module: str, csv_path):
        """Bulk import word rows from a CSV file."""
        self.create_tables()
        csv_path = Path(csv_path)
        if not csv_path.exists():
            return

        for row in self._read_csv_rows(csv_path):
            lvl_raw = row.get("level", "1")
            try:
                lvl = int(lvl_raw)
            except ValueError:
                lvl = 1

            term = (row.get("term") or "").strip()
            if not term:
                continue

            definition = (row.get("definition") or "").strip()
            example = (row.get("example") or "").strip()
            synonyms = (row.get("synonyms") or "").strip()

            self.insert_word(
                module=module,
                level=lvl,
                term=term,
                definition=definition,
                example=example,
                synonyms=synonyms
            )

    def import_questions_from_folder(self, module: str, folder):
        """Bulk import questions from a folder of CSV files."""
        self.create_tables()
        folder = Path(folder)

        # Use canonical internal keys for every imported file.
        mapping = [
            ("mcq.csv", "mcq"),
            ("tf.csv", "tf"),
            ("fill_blank.csv", "fill_blank"),
            ("word_bank_gap.csv", "word_bank_gap"),
            ("dialogue_mcq.csv", "dialogue_mcq"),
        ]

        for filename, qtype in mapping:
            path = folder / filename
            if not path.exists():
                continue
            self.import_questions_csv(module=module, csv_path=path, default_qtype=qtype)

    def import_questions_csv(self, module: str, csv_path, default_qtype: str):
        """Bulk import questions from a single CSV file."""
        self._import_questions_csv(module=module, csv_path=csv_path, default_qtype=default_qtype)

    def _import_questions_csv(self, module: str, csv_path, default_qtype: str):
        """Import a single questions CSV file into the database."""
        self.create_tables()
        csv_path = Path(csv_path)

        conn = self.connect()
        cur = conn.cursor()

        for row in self._read_csv_rows(csv_path):
            level_raw = row.get("level", "1")
            try:
                level = int(level_raw)
            except ValueError:
                level = 1

            question_type = self._canonical_question_type(
                raw_qtype=row.get("question_type"),
                fallback=default_qtype,
            )

            question = row.get("question")
            option_a = row.get("option_a")
            option_b = row.get("option_b")
            option_c = row.get("option_c")
            option_d = row.get("option_d")
            correct_option = row.get("correct_option")

            sentence_with_gap = row.get("sentence_with_gap")
            option_1to6 = row.get("option_1to6") or row.get("option_1_2_3_4_5_6")
            correct_answer = row.get("correct_answer") or row.get("correct_option")

            dialogue = row.get("dialogue")
            statement = row.get("statement")
            explanation = row.get("explanation")

            cur.execute(
                """
                INSERT INTO questions (
                    module, level, question_type,
                    question, option_a, option_b, option_c, option_d, correct_option,
                    sentence_with_gap, option_1to6, correct_answer,
                    dialogue, statement,
                    explanation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    module, level, question_type,
                    question, option_a, option_b, option_c, option_d, correct_option,
                    sentence_with_gap, option_1to6, correct_answer,
                    dialogue, statement,
                    explanation
                ),
            )

        conn.commit()