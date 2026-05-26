import sys
import os

# Load .env if available
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
except ImportError:
    pass

try:
    import pymysql
    conn = pymysql.connect(
        host=os.environ.get('MYSQL_HOST', 'localhost'),
        user=os.environ.get('MYSQL_USER', 'root'),
        password=os.environ.get('MYSQL_PASSWORD', ''),
        port=int(os.environ.get('MYSQL_PORT', 3306))
    )
    conn.close()
    print(' MySQL OK')
    sys.exit(0)
except Exception as e:
    print(' MySQL ERROR:', e)
    sys.exit(1)
