import sqlite3
from pathlib import Path


CURRENT_FILE = Path(__file__).resolve()
DB_DIR = CURRENT_FILE.parent
DB_PATH = DB_DIR / "pratigo.db"


class DatabaseManager:
    """SQLite veritabanı ile etkileşimi yöneten basit sınıf."""

    def __init__(self, db_path: Path | None = None):
        self.db_path = db_path or DB_PATH
        self.connection: sqlite3.Connection | None = None

    def connect(self):
        """Veritabanına bağlanır."""
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path)
        return self.connection

    def close(self):
        """Bağlantıyı kapatır."""
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def create_tables(self):
        """Gerekli tabloları oluşturur (words tablosu)."""
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module TEXT NOT NULL,     -- 'medical', 'law', 'technical_services'
                level INTEGER NOT NULL,   -- 1..10
                term TEXT NOT NULL,
                definition TEXT,
                example TEXT,
                synonyms TEXT
            );
            """
        )

        conn.commit()

    def insert_word(self, module: str, level: int, term: str,
                    definition: str, example: str, synonyms: str = ""):
        """Tek bir kelime kaydı ekler."""
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO words (module, level, term, definition, example, synonyms)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (module, level, term, definition, example, synonyms),
        )

        conn.commit()

    def get_words_for_level(self, module: str, level: int) -> list[dict]:
        """
        Belirli bir module + level için kelime kartlarını döner.
        Çıktı: [{term: ..., definition: ..., example: ..., synonyms: ...}, ...]
        """
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT term, definition, example, synonyms
            FROM words
            WHERE module = ? AND level = ?
            ORDER BY id ASC;
            """,
            (module, level),
        )

        rows = cursor.fetchall()

        words = []
        for term, definition, example, synonyms in rows:
            words.append(
                {
                    "term": term,
                    "definition": definition,
                    "example": example,
                    "synonyms": synonyms,
                }
            )

        return words
    
    def get_available_levels(self, module: str) -> list[int]:
        """
        Verilen module için (medical/law/technical_services)
        veritabanında hangi level'lerin mevcut olduğunu döner.
        Örn: [1, 2, 3]
        """
        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT DISTINCT level
            FROM words
            WHERE module = ?
            ORDER BY level ASC;
            """,
            (module,),
        )

        rows = cursor.fetchall()
        return [row[0] for row in rows]

