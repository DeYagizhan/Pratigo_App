import sqlite3
from pathlib import Path

CURRENT_FILE = Path(__file__).resolve()
DB_DIR = CURRENT_FILE.parent
DB_PATH = DB_DIR / "pratigo.db"


class DatabaseManager:
    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or DB_PATH
        self.connection: sqlite3.Connection | None = None

    # ------------------------
    # Connection
    # ------------------------
    def connect(self):
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path)
        return self.connection

    def close(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    # ------------------------
    # Tables + Migration
    # ------------------------
    def create_tables(self):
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

        # ---- MIGRATION: user_progress kolonları eksikse ekle ----
        self._ensure_user_progress_columns()

    def _ensure_user_progress_columns(self):
        """
        Eski DB şemasında user_progress tablosunda kolonlar eksik olabiliyor.
        Özellikle best_score / total_questions hatası buradan geliyordu.
        """
        conn = self.connect()
        cur = conn.cursor()

        cur.execute("PRAGMA table_info(user_progress);")
        cols = {row[1] for row in cur.fetchall()}  # row[1] = column name

        # Bu kolonlar yoksa ekle (SQLite ALTER TABLE ADD COLUMN)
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
    # INSERT HELPERS (IMPORT SCRIPTS NEED THESE)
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
        """
        import_medical_from_csv.py bunu çağırıyor.
        """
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
        """
        import_medical_questions.py genelde buna benzer bir insert ister.
        """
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
    def init_progress_for_module(self, module: str, max_level: int = 10):
        """
        İlk kurulum: module için 1..max_level kayıtlarını oluşturur.
        Varsayılan: sadece Level 1 unlocked.
        """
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

    # Backward compatible wrappers
    def init_medical_progress(self):
        self.init_progress_for_module("medical", max_level=10)

    def init_law_progress(self):
        self.init_progress_for_module("law", max_level=10)

    def init_technical_services_progress(self):
        self.init_progress_for_module("technical_services", max_level=10)

    def get_unlocked_levels(self, module: str) -> list[int]:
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

    def mark_level_result(self, module: str, level: int, score: int, total: int, passed: bool, max_level: int = 10):
        """
        Level sonucu kaydet.
        - best_score günceller
        - total_questions kaydeder
        - passed ise: level completed + next level unlock (eğer max_level içinde)
        """
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        # satır yoksa oluştur
        cur.execute(
            """
            INSERT OR IGNORE INTO user_progress (module, level, is_unlocked)
            VALUES (?, ?, 1);
            """,
            (module, level),
        )

        # best_score + total_questions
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
        self.create_tables()
        conn = self.connect()
        cur = conn.cursor()

        rows = cur.execute(
            """
            SELECT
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
                    "question_type": r[0],
                    "question": r[1],
                    "option_a": r[2],
                    "option_b": r[3],
                    "option_c": r[4],
                    "option_d": r[5],
                    "correct_option": r[6],
                    "sentence_with_gap": r[7],
                    "option_1to6": r[8],
                    "correct_answer": r[9],
                    "dialogue": r[10],
                    "statement": r[11],
                    "explanation": r[12],
                }
            )
        return out

    # ------------------------
    # WORDS HELPERS
    # ------------------------
    def get_words_for_level(self, module: str, level: int) -> list[dict]:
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
