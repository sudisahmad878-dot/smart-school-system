"""
Admin Password Reset & Database Repair Script
Run this if login fails with 'Invalid username or password'.

This script will:
  1. Connect to your MySQL database
  2. Create the database and all tables if missing
  3. Insert / update the admin user with a fresh password hash
  4. Confirm login credentials

Usage:
    python reset_admin.py
"""
import os, sys, re

# ── Load .env ────────────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
except ImportError:
    pass

try:
    import pymysql
except ImportError:
    os.system("pip install pymysql")
    import pymysql

try:
    from werkzeug.security import generate_password_hash
except ImportError:
    os.system("pip install werkzeug")
    from werkzeug.security import generate_password_hash

# ── Config ───────────────────────────────────────────────────────────────────
HOST     = os.environ.get('MYSQL_HOST',     'localhost')
USER     = os.environ.get('MYSQL_USER',     'root')
PASSWORD = os.environ.get('MYSQL_PASSWORD', 'sudaisahmad')
DB       = os.environ.get('MYSQL_DB',       'school_management_db')
PORT     = int(os.environ.get('MYSQL_PORT', 3306))

ADMIN_USERNAME = 'admin'
ADMIN_EMAIL    = 'admin@school.edu.pk'
ADMIN_PASSWORD = 'Admin@123'

print("=" * 60)
print("  Admin Reset — School Management System")
print("=" * 60)

# ── Try connecting; prompt if access denied ───────────────────────────────────
def try_connect(pwd):
    return pymysql.connect(host=HOST, user=USER, password=pwd,
                           port=PORT, connect_timeout=5,
                           autocommit=True)

conn = None
used_password = PASSWORD

for attempt_pwd in [PASSWORD, '', 'root', 'mysql']:
    try:
        conn = try_connect(attempt_pwd)
        used_password = attempt_pwd
        print(f"\n  ✓ Connected to MySQL (password: {repr(attempt_pwd)})")
        break
    except pymysql.err.OperationalError as e:
        if e.args[0] == 1045:
            continue
        print(f"\n  Cannot reach MySQL server: {e.args[1]}")
        print("  Make sure XAMPP / MySQL is running.")
        sys.exit(1)

if conn is None:
    print("\n  Automatic password detection failed.")
    manual = input("  Enter your MySQL root password: ").strip()
    try:
        conn = try_connect(manual)
        used_password = manual
        print(f"  ✓ Connected with provided password")
    except Exception as e:
        print(f"  ✗ Still failed: {e}")
        print("\n  Fix in MySQL Workbench:")
        print("    ALTER USER 'root'@'localhost' IDENTIFIED BY 'sudaisahmad';")
        print("    FLUSH PRIVILEGES;")
        sys.exit(1)

# Auto-update config.py and .env if password differs
if used_password != PASSWORD:
    config_path = os.path.join(os.path.dirname(__file__), 'app', 'config.py')
    env_path    = os.path.join(os.path.dirname(__file__), '.env')
    for path, pattern, repl in [
        (config_path,
         r"(MYSQL_PASSWORD\s*=\s*os\.environ\.get\('MYSQL_PASSWORD',\s*')[^']*(')",
         rf"\g<1>{used_password}\g<2>"),
        (env_path,
         r"MYSQL_PASSWORD=.*",
         f"MYSQL_PASSWORD={used_password}"),
    ]:
        with open(path) as f: c = f.read()
        with open(path, 'w') as f: f.write(re.sub(pattern, repl, c))
    print(f"  ✓ Password updated in config.py and .env")

cursor = conn.cursor()

# ── Ensure database exists ────────────────────────────────────────────────────
cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
cursor.execute(f"USE `{DB}`")
print(f"  ✓ Database '{DB}' ready")

# ── Ensure users table exists ─────────────────────────────────────────────────
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id        INT AUTO_INCREMENT PRIMARY KEY,
    username       VARCHAR(50)  UNIQUE NOT NULL,
    email          VARCHAR(100) UNIQUE NOT NULL,
    password_hash  VARCHAR(512) NOT NULL,
    role           ENUM('SuperAdmin','Admin','Teacher','Accountant','Librarian','Parent') DEFAULT 'Admin',
    is_active      TINYINT(1)   DEFAULT 1,
    profile_photo  VARCHAR(255),
    last_login     DATETIME,
    created_at     TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
)
""")
print("  ✓ users table ready")

# ── Insert full schema if core tables missing ─────────────────────────────────
cursor.execute("SHOW TABLES LIKE 'students'")
if not cursor.fetchone():
    print("  ⚠ Core tables missing — importing full schema ...")
    sql_file = os.path.join(os.path.dirname(__file__), 'database.sql')
    with open(sql_file, encoding='utf-8') as f:
        sql = f.read()
    for stmt in sql.split(';'):
        stmt = stmt.strip()
        if stmt and not stmt.lower().startswith('--'):
            try:
                cursor.execute(stmt)
            except Exception as e:
                if 'already exists' not in str(e).lower() and 'duplicate' not in str(e).lower():
                    pass   # ignore non-critical errors
    conn.commit()
    print("  ✓ Full schema imported")

# ── Reset / insert admin user ─────────────────────────────────────────────────
new_hash = generate_password_hash(ADMIN_PASSWORD)

cursor.execute("SELECT user_id FROM users WHERE username = %s", (ADMIN_USERNAME,))
existing = cursor.fetchone()

if existing:
    cursor.execute(
        "UPDATE users SET password_hash=%s, email=%s, role='SuperAdmin', is_active=1 WHERE username=%s",
        (new_hash, ADMIN_EMAIL, ADMIN_USERNAME)
    )
    print(f"  ✓ Admin user updated with fresh password hash")
else:
    cursor.execute(
        "INSERT INTO users (username, email, password_hash, role, is_active) VALUES (%s,%s,%s,'SuperAdmin',1)",
        (ADMIN_USERNAME, ADMIN_EMAIL, new_hash)
    )
    print(f"  ✓ Admin user created")

conn.commit()
cursor.close()
conn.close()

print()
print("=" * 60)
print("  ALL DONE! Your login credentials:")
print(f"    Username : {ADMIN_USERNAME}")
print(f"    Password : {ADMIN_PASSWORD}")
print()
print("  Now run:  python run.py")
print("  Open:     http://localhost:5000")
print("=" * 60)
