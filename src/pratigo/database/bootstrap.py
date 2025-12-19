from pathlib import Path

from pratigo.database.database_manager import DatabaseManager


def bootstrap_database():
    """
    App startında 1 kez çağrılır.
    - Schema hazırlar
    - Gerekli kolonları migrate eder
    - Progress init eder
    - Eğer DB boşsa CSV'lerden medical seed eder

    ✅ Hazır DB instance'ını geri döndürür (shared DB)
    """

    db = DatabaseManager()
    db.create_tables()
    db.ensure_schema_migrations()

    # progress kayıtlarını garanti et (Level 1 unlocked)
    db.init_progress_for_module("medical", max_level=10)
    db.init_progress_for_module("law", max_level=10)
    db.init_progress_for_module("technical_services", max_level=10)

    # -------------------------------------------------
    # Seed MEDICAL (DB boşsa)
    # -------------------------------------------------

    base = Path(__file__).resolve().parents[1]  # .../src/pratigo
    data_dir = base / "data"

    # 🔹 WORDS CSV (data/medical_words.csv)
    words_csv = data_dir / "medical_words.csv"
    if words_csv.exists():
        if db.count_words("medical") == 0:
            db.import_words_from_csv(
                module="medical",
                csv_path=words_csv
            )

    # 🔹 QUESTIONS CSV (data/questions/medical/*.csv)
    medical_questions_dir = data_dir / "questions" / "medical"
    if medical_questions_dir.exists():
        if db.count_questions("medical") == 0:
            db.import_questions_from_folder(
                module="medical",
                folder=medical_questions_dir
            )

    # ❌ db.close() YOK
    # DB artık MainWindow tarafından yönetilecek


        # -------------------------------------------------
    # Seed LAW (DB boşsa)
    # -------------------------------------------------
    law_words_csv = data_dir / "law_words.csv"
    if law_words_csv.exists():
        if db.count_words("law") == 0:
            db.import_words_from_csv(
                module="law",
                csv_path=law_words_csv
            )

    law_questions_dir = data_dir / "questions" / "law"
    if law_questions_dir.exists():
        if db.count_questions("law") == 0:
            db.import_questions_from_folder(
                module="law",
                folder=law_questions_dir
            )


    # -------------------------------------------------
    # Seed TECHNICAL SERVICES (DB boşsa)
    # -------------------------------------------------
    tech_words_csv = data_dir / "technical_services_words.csv"
    if tech_words_csv.exists():
        if db.count_words("technical_services") == 0:
            db.import_words_from_csv(
                module="technical_services",
                csv_path=tech_words_csv
            )

    tech_questions_dir = data_dir / "questions" / "technical_services"
    if tech_questions_dir.exists():
        if db.count_questions("technical_services") == 0:
            db.import_questions_from_folder(
                module="technical_services",
                folder=tech_questions_dir
            )



    return db



