import csv
import sys
from pathlib import Path

# -------------------------------
# PYTHON PATH AYARI
# -------------------------------
# Bu kısım, proje kökünü ve src klasörünü Python'un arama yoluna ekler.
# Böylece "import pratigo" sorunsuz çalışır.

CURRENT_FILE = Path(__file__).resolve()
# .../Pratigo_App/src/pratigo/database/import_medical_from_csv.py
DATABASE_DIR = CURRENT_FILE.parent           # .../src/pratigo/database
PRATIGO_DIR = DATABASE_DIR.parent            # .../src/pratigo
SRC_DIR = PRATIGO_DIR.parent                 # .../src

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Artık pratigo paketini içeri aktarabiliriz
from pratigo.database.database_manager import DatabaseManager


def import_medical_from_csv():
    # CSV dosyasının yolu: src/pratigo/data/medical_words.csv
    data_dir = PRATIGO_DIR / "data"
    csv_path = data_dir / "medical_words.csv"

    if not csv_path.exists():
        print(f"[ERROR] CSV file not found at: {csv_path}")
        return

    db = DatabaseManager()
    db.create_tables()  # emin olmak için

    conn = db.connect()
    cursor = conn.cursor()

    # Önce medical kayıtlarını temizleyelim (baştan yüklemek için)
    cursor.execute("DELETE FROM words WHERE module = 'medical';")
    conn.commit()

    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        count = 0
        for row in reader:
            module = row.get("module", "").strip()
            level_str = row.get("level", "").strip()
            term = row.get("term", "").strip()
            definition = row.get("definition", "").strip()
            example = row.get("example", "").strip()
            synonyms = row.get("synonyms", "").strip()

            if not module or not level_str or not term:
                # Boş veya eksik satırlar varsa atla
                continue

            try:
                level = int(level_str)
            except ValueError:
                print(f"[WARNING] Invalid level value: {level_str}, skipping row.")
                continue

            db.insert_word(
                module=module,
                level=level,
                term=term,
                definition=definition,
                example=example,
                synonyms=synonyms,
            )
            count += 1

    db.close()
    print(f"Imported {count} rows from {csv_path} into words table.")


if __name__ == "__main__":
    import_medical_from_csv()
