"""Database bootstrap and seed helpers."""

from __future__ import annotations

from pathlib import Path

from pratigo.database.database_manager import DatabaseManager
from pratigo.core.constants import MAX_LEVELS
from pratigo.core.module_registry import iter_module_specs
from pratigo.core import paths

QUESTION_TYPE_FILES = [
    ("mcq.csv", "mcq"),
    ("tf.csv", "tf"),
    ("fill_blank.csv", "fill_blank"),
    ("word_bank_gap.csv", "word_bank_gap"),
    ("dialogue_mcq.csv", "dialogue_mcq"),
]


def bootstrap_database(db_path: Path) -> DatabaseManager:
    """Initialize schema, seed data, and return the shared DB manager."""
    db = DatabaseManager(db_path=db_path)
    db.create_tables()
    db.ensure_schema_migrations()

    for spec in iter_module_specs():
        db.init_progress_for_module(spec.key, max_level=MAX_LEVELS)

    data_dir = paths.data_dir()
    for spec in iter_module_specs():
        _seed_module_data(db=db, data_dir=data_dir, module_key=spec.key)

    # Normalize first so legacy names do not trigger false "missing" checks.
    _normalize_question_types(db)

    # Backfill question types that are missing in already-seeded user DBs.
    for spec in iter_module_specs():
        _repair_missing_question_types(db=db, data_dir=data_dir, module_key=spec.key)

    # Safety net for any remaining non-canonical type labels.
    _normalize_question_types(db)

    return db


def _seed_module_data(db: DatabaseManager, data_dir: Path, module_key: str) -> None:
    """Seed words/questions for a module only when that module is empty."""
    words_csv = data_dir / f"{module_key}_words.csv"
    if words_csv.exists() and db.count_words(module_key) == 0:
        db.import_words_from_csv(module=module_key, csv_path=words_csv)

    questions_dir = data_dir / "questions" / module_key
    if questions_dir.exists() and db.count_questions(module_key) == 0:
        db.import_questions_from_folder(module=module_key, folder=questions_dir)


def _repair_missing_question_types(db: DatabaseManager, data_dir: Path, module_key: str) -> None:
    """Import only missing question-type datasets for already-seeded modules."""
    questions_dir = data_dir / "questions" / module_key
    if not questions_dir.exists():
        return

    for filename, qtype in QUESTION_TYPE_FILES:
        csv_path = questions_dir / filename
        if not csv_path.exists():
            continue
        if db.count_questions_by_type(module=module_key, question_type=qtype) > 0:
            continue
        db.import_questions_csv(module=module_key, csv_path=csv_path, default_qtype=qtype)


def _normalize_question_types(db: DatabaseManager) -> None:
    """Map legacy question_type labels to canonical internal keys."""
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
