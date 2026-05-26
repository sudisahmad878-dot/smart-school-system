"""
Database Setup Script
Run this once to initialize the database schema and default data.
Usage: python scripts/setup_db.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import pymysql
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Installing required packages...")
    os.system("pip install pymysql python-dotenv")
    import pymysql
    from dotenv import load_dotenv
    load_dotenv()

host     = os.environ.get('MYSQL_HOST', 'localhost')
user     = os.environ.get('MYSQL_USER', 'root')
password = os.environ.get('MYSQL_PASSWORD', 'sudaisahmad')
port     = int(os.environ.get('MYSQL_PORT', 3306))

sql_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'database.sql')

try:
    conn = pymysql.connect(host=host, user=user, password=password, port=port)
    cursor = conn.cursor()
    print(f"Connected to MySQL at {host}:{port}")
    
    with open(sql_file, 'r', encoding='utf-8') as f:
        sql = f.read()
    
    # Execute each statement
    for statement in sql.split(';'):
        stmt = statement.strip()
        if stmt and not stmt.startswith('--'):
            try:
                cursor.execute(stmt)
            except Exception as e:
                if 'already exists' not in str(e).lower() and 'duplicate' not in str(e).lower():
                    print(f"Warning: {e}")
    
    conn.commit()
    print("✓ Database schema created successfully!")
    print("✓ Default admin user: admin / Admin@123")
    print("✓ Sample classes and subjects inserted.")
    print("\nYou can now run the application with: python run.py")
    cursor.close()
    conn.close()
except pymysql.Error as e:
    print(f"Database connection error: {e}")
    print("Please check your MySQL credentials in .env file")
    sys.exit(1)