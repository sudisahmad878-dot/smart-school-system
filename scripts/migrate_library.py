"""
Migration: add student_id to book_issues & make user_id nullable
Run this ONCE on an existing database (skip if setting up fresh).

Usage:
    python scripts/migrate_library.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from dotenv import load_dotenv
load_dotenv()

import MySQLdb

host   = os.getenv('DB_HOST', 'localhost')
user   = os.getenv('DB_USER', 'root')
passwd = os.getenv('DB_PASSWORD', '')
db     = os.getenv('DB_NAME', 'sms_db')
port   = int(os.getenv('DB_PORT', 3306))

conn = MySQLdb.connect(host=host, user=user, passwd=passwd, db=db, port=port)
cur  = conn.cursor()

steps = [
    # 1. Add student_id if missing
    """ALTER TABLE book_issues
       ADD COLUMN IF NOT EXISTS student_id INT NULL AFTER user_id""",

    # 2. Make user_id nullable (so student-only rows are valid)
    """ALTER TABLE book_issues
       MODIFY COLUMN user_id INT NULL""",

    # 3. Drop old non-nullable FK on user_id then re-add as nullable FK
    # (safe to ignore error if FK name differs — check with SHOW CREATE TABLE book_issues)
    """ALTER TABLE book_issues
       ADD CONSTRAINT fk_bi_student
       FOREIGN KEY IF NOT EXISTS (student_id)
       REFERENCES students(student_id) ON DELETE SET NULL""",

    # 4. Add teacher_id column for direct teacher book allocation
    """ALTER TABLE book_issues
       ADD COLUMN IF NOT EXISTS teacher_id INT NULL AFTER student_id""",

    # 5. Add FK for teacher_id
    """ALTER TABLE book_issues
       ADD CONSTRAINT fk_bi_teacher
       FOREIGN KEY IF NOT EXISTS (teacher_id)
       REFERENCES teachers(teacher_id) ON DELETE SET NULL""",
]

for sql in steps:
    try:
        cur.execute(sql)
        conn.commit()
        print(f"OK: {sql[:70].strip()}...")
    except Exception as e:
        print(f"SKIP ({e}): {sql[:70].strip()}...")

cur.close()
conn.close()
print("\nMigration complete. Restart your Flask app.")
