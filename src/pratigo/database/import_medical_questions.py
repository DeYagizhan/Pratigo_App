import csv
import sys
from pathlib import Path

# src klasörünü import path'e ekle (pratigo importu için)
CURRENT_FILE = Path(__file__).resolve()
DATABASE_DIR = CURRENT_FILE.parent          # .../database
PRATIGO_DIR = DATABASE_DIR.parent           # .../pratigo
SRC_DIR = PRATIGO_DIR.parent                # .../src

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pratigo.database.database_manager import DatabaseManager

DATA_DIR = PRATIGO_DIR / "data" / "questions" / "medical"


def _read_csv(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def import_medical_all_questions():
    db = DatabaseManager()
    db.create_tables()
    conn = db.connect()
    cur = conn.cursor()

    # Eski medical soruları sil (tekrar import için)
    cur.execute("DELETE FROM questions WHERE module = 'medical';")
    conn.commit()

    total = 0

    # 1) MCQ
    for r in _read_csv(DATA_DIR / "mcq.csv"):
        cur.execute("""
        INSERT INTO questions (
            module, level, question_type,
            question, option_a, option_b, option_c, option_d,
            correct_option, explanation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            r["module"].strip(),
            int(r["level"]),
            r["question_type"].strip(),
            r["question"].strip(),
            r["option_a"].strip(),
            r["option_b"].strip(),
            r["option_c"].strip(),
            r["option_d"].strip(),
            r["correct_option"].strip(),
            r.get("explanation", "").strip(),
        ))
        total += 1

    # 2) Fill-in-the-Blank
    for r in _read_csv(DATA_DIR / "fill_blank.csv"):
        cur.execute("""
        INSERT INTO questions (
            module, level, question_type,
            sentence_with_gap, correct_answer, explanation
        ) VALUES (?, ?, ?, ?, ?, ?);
        """, (
            r["module"].strip(),
            int(r["level"]),
            r["question_type"].strip(),
            r["sentence_with_gap"].strip(),
            r["correct_answer"].strip(),
            r.get("explanation", "").strip(),
        ))
        total += 1

    # 3) Word Bank Gap
    for r in _read_csv(DATA_DIR / "word_bank_gap.csv"):
        cur.execute("""
        INSERT INTO questions (
            module, level, question_type,
            sentence_with_gap, option_1to6, correct_answer, explanation
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (
            r["module"].strip(),
            int(r["level"]),
            r["question_type"].strip(),
            r["sentence_with_gap"].strip(),
            r["option_1to6"].strip(),
            r["correct_answer"].strip(),
            r.get("explanation", "").strip(),
        ))
        total += 1

    # 4) Dialogue MCQ
    for r in _read_csv(DATA_DIR / "dialogue_mcq.csv"):
        cur.execute("""
        INSERT INTO questions (
            module, level, question_type,
            dialogue, question,
            option_a, option_b, option_c, option_d,
            correct_option, explanation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            r["module"].strip(),
            int(r["level"]),
            r["question_type"].strip(),
            r["dialogue"].strip(),
            r["question"].strip(),
            r["option_a"].strip(),
            r["option_b"].strip(),
            r["option_c"].strip(),
            r["option_d"].strip(),
            r["correct_option"].strip(),
            r.get("explanation", "").strip(),
        ))
        total += 1

    # 5) TF
    for r in _read_csv(DATA_DIR / "tf.csv"):
        cur.execute("""
        INSERT INTO questions (
            module, level, question_type,
            statement, correct_answer, explanation
        ) VALUES (?, ?, ?, ?, ?, ?);
        """, (
            r["module"].strip(),
            int(r["level"]),
            r["question_type"].strip(),
            r["statement"].strip(),
            r["correct_answer"].strip(),
            r.get("explanation", "").strip(),
        ))
        total += 1

    conn.commit()
    db.close()

    print(f"[OK] Imported {total} questions into SQLite (medical).")


if __name__ == "__main__":
    import_medical_all_questions()
