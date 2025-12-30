"""Database bootstrap and seed helpers."""

from __future__ import annotations

from pathlib import Path

from pratigo.database.database_manager import DatabaseManager
from pratigo.core.constants import MAX_LEVELS
from pratigo.core.module_registry import iter_module_specs
from pratigo.core import paths


def bootstrap_database(db_path: Path) -> DatabaseManager:
    """
    App startında 1 kez çağrılır.
    - Schema hazırlar
    - Gerekli kolonları migrate eder
    - Progress init eder
    - Eğer DB boşsa CSV'lerden seed eder

    ✅ Hazır DB instance'ını geri döndürür (shared DB)
    """

    db = DatabaseManager(db_path=db_path)
    db.create_tables()
    db.ensure_schema_migrations()

    # progress kayıtlarını garanti et (Level 1 unlocked)
    for spec in iter_module_specs():
        db.init_progress_for_module(spec.key, max_level=MAX_LEVELS)

    data_dir = paths.data_dir()

    for spec in iter_module_specs():
        _seed_module_data(db=db, data_dir=data_dir, module_key=spec.key)

    # -------------------------------------------------
    # ✅ Normalize question_type values (safety net)
    # Ensures UI + image resolver always see canonical keys.
    # -------------------------------------------------
    _normalize_question_types(db)

    # ❌ db.close() YOK — DB MainWindow tarafından yönetilecek
    return db


def _seed_module_data(db: DatabaseManager, data_dir: Path, module_key: str) -> None:
    """
    Seed words/questions for a module if the database is empty for that module.
    """
    words_csv = data_dir / f"{module_key}_words.csv"
    if words_csv.exists() and db.count_words(module_key) == 0:
        db.import_words_from_csv(module=module_key, csv_path=words_csv)

    questions_dir = data_dir / "questions" / module_key
    if questions_dir.exists() and db.count_questions(module_key) == 0:
        db.import_questions_from_folder(module=module_key, folder=questions_dir)


def _normalize_question_types(db: DatabaseManager) -> None:
    """
    CSV'lerde eski/uzun isimler varsa, canonical key'lere çevir.
    Safe: sadece bilinen tipleri map eder.
    """
    conn = db.connect()
    cur = conn.cursor()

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

    # Normalize by lower(trim)
    for old, new in mapping.items():
        cur.execute(
            """
            UPDATE questions
            SET question_type = ?
            WHERE LOWER(TRIM(question_type)) = LOWER(TRIM(?));
            """,
            (new, old),
        )

    conn.commit()
