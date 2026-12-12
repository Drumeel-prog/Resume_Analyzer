"""
One-time database migration script.

Safely adds authentication support (a new 'users' table and a
'user_id' column on 'resumes') to the EXISTING SQLite database
WITHOUT deleting or altering any existing rows.

Why this script exists:
    Flask-SQLAlchemy's db.create_all() only creates tables that don't
    exist yet - it will NOT add a new column to a table that already
    exists. Since 'resumes' already exists with real data in it, we
    need a plain ALTER TABLE to add the new user_id column safely.

Usage (run once, from the project root - same folder as run.py):
    python migrate_db.py

Safe to re-run: every step checks whether it has already been applied
before doing anything.
"""
import os
import sqlite3

# Resolve the DB path relative to this script's location, so it works
# no matter what directory you run it from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'instance', 'resume_analyzer.db')


def table_exists(cursor, table_name):
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,)
    )
    return cursor.fetchone() is not None


def column_exists(cursor, table_name, column_name):
    cursor.execute(f"PRAGMA table_info({table_name})")
    return any(row[1] == column_name for row in cursor.fetchall())


def migrate():
    if not os.path.exists(DB_PATH):
        print(f"No existing database found at: {DB_PATH}")
        print("Nothing to migrate - it will be created fresh the next time the app starts.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Create the 'users' table if it doesn't exist yet.
    if not table_exists(cursor, 'users'):
        cursor.execute('''
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name VARCHAR(150) NOT NULL,
                email VARCHAR(255) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at DATETIME
            )
        ''')
        print("[OK] Created 'users' table.")
    else:
        print("[SKIP] 'users' table already exists.")

    # 2. Add columns to the existing 'resumes' table if missing.
    if table_exists(cursor, 'resumes'):
        if not column_exists(cursor, 'resumes', 'user_id'):
            cursor.execute(
                'ALTER TABLE resumes ADD COLUMN user_id INTEGER REFERENCES users(id)'
            )
            print("[OK] Added 'user_id' column to 'resumes' table.")
        else:
            print("[SKIP] 'user_id' column already exists on 'resumes'.")

        if not column_exists(cursor, 'resumes', 'detected_profession'):
            cursor.execute(
                'ALTER TABLE resumes ADD COLUMN detected_profession VARCHAR(100)'
            )
            print("[OK] Added 'detected_profession' column to 'resumes' table.")
        else:
            print("[SKIP] 'detected_profession' column already exists on 'resumes'.")
    else:
        print("[INFO] 'resumes' table not found - it will be created fresh by the app.")

    conn.commit()

    # Report on data safety
    cursor.execute("SELECT COUNT(*) FROM resumes") if table_exists(cursor, 'resumes') else None
    try:
        cursor.execute("SELECT COUNT(*) FROM resumes")
        resume_count = cursor.fetchone()[0]
        print(f"\nExisting resumes preserved: {resume_count}")
        print("These will show as 'unowned' until claimed - handled in a later step.")
    except sqlite3.Error:
        pass

    conn.close()
    print("\nMigration complete. No existing data was deleted or modified.")


if __name__ == '__main__':
    migrate()
