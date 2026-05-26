"""
MySQL Connection Tester
Run this FIRST to verify your MySQL password before starting the app.

Usage:
    python test_connection.py
"""
import sys

try:
    import pymysql
except ImportError:
    import os
    os.system("pip install pymysql")
    import pymysql

# ── Try these passwords in order ─────────────────────────────────────────────
PASSWORDS_TO_TRY = [
    "sudaisahmad",   # Default set in config
    "",              # No password (MySQL default install)
    "root",          # Common default
    "mysql",         # Common default
    "admin",         # Common default
]

HOST = "localhost"
USER = "root"
PORT = 3306

print("=" * 60)
print("  MySQL Connection Tester — School Management System")
print("=" * 60)
print(f"\nTesting connection to MySQL at {HOST}:{PORT} as '{USER}'...\n")

working_password = None

for pwd in PASSWORDS_TO_TRY:
    display = repr(pwd) if pwd else "(empty / no password)"
    try:
        conn = pymysql.connect(host=HOST, user=USER, password=pwd, port=PORT, connect_timeout=5)
        conn.close()
        working_password = pwd
        print(f"  ✓ SUCCESS with password: {display}")
        break
    except pymysql.err.OperationalError as e:
        code = e.args[0]
        if code == 1045:
            print(f"  ✗ Wrong password: {display}")
        elif code == 2003:
            print(f"\n  ERROR: Cannot connect to MySQL server at {HOST}:{PORT}")
            print("  Make sure MySQL/XAMPP is running.\n")
            sys.exit(1)
        else:
            print(f"  ✗ Error {code}: {e.args[1]}")

print()

if working_password is None:
    print("─" * 60)
    print("  NONE of the common passwords worked.")
    print("\n  Please enter your MySQL root password manually:")
    custom = input("  Password: ").strip()
    try:
        conn = pymysql.connect(host=HOST, user=USER, password=custom, port=PORT, connect_timeout=5)
        conn.close()
        working_password = custom
        print(f"\n  ✓ SUCCESS with password: {repr(custom)}")
    except Exception as e:
        print(f"\n  ✗ Still failed: {e}")
        print("\n  Steps to fix in MySQL Workbench or command line:")
        print("    ALTER USER 'root'@'localhost' IDENTIFIED BY 'sudaisahmad';")
        print("    FLUSH PRIVILEGES;")
        sys.exit(1)

if working_password is not None:
    print("─" * 60)
    print(f"\n  Your working MySQL password is: {repr(working_password)}")
    print()

    # Auto-update config.py and .env
    import os, re

    config_path = os.path.join(os.path.dirname(__file__), "app", "config.py")
    env_path    = os.path.join(os.path.dirname(__file__), ".env")

    with open(config_path) as f:
        content = f.read()
    new_content = re.sub(
        r"(MYSQL_PASSWORD\s*=\s*os\.environ\.get\('MYSQL_PASSWORD',\s*')[^']*(')",
        rf"\g<1>{working_password}\g<2>", content)
    with open(config_path, "w") as f:
        f.write(new_content)

    with open(env_path) as f:
        env = f.read()
    env = re.sub(r"MYSQL_PASSWORD=.*", f"MYSQL_PASSWORD={working_password}", env)
    with open(env_path, "w") as f:
        f.write(env)

    print("  ✓ app/config.py  — updated automatically")
    print("  ✓ .env           — updated automatically")

    print("\n  Next steps:")
    print("    1. python scripts/setup_db.py   ← creates the database")
    print("    2. python run.py                 ← starts the app")
    print("    3. Open http://localhost:5000")
    print("    4. Login: admin / Admin@123")
    print()
