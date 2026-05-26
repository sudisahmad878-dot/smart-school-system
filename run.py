"""
Advanced 3-Dimensional School Management System
Entry point for running the Flask application.
"""
import os

# Load .env BEFORE importing app so config.py picks up the values
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
except ImportError:
    pass  # python-dotenv not installed; rely on hardcoded defaults in config.py

from app.app import app

if __name__ == '__main__':
    env = os.environ.get('FLASK_ENV', 'development')
    debug = env == 'development'
    port = int(os.environ.get('PORT', 5000))
    print(f"Starting School Management System on http://localhost:{port}")
    print(f"Default login: admin / Admin@123")
    app.run(debug=debug, host='0.0.0.0', port=port)
