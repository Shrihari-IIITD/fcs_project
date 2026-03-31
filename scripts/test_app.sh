#!/bin/bash
# Test script for Secure Job Search Platform

cd /home/iiitd/securejob
source venv/bin/activate

echo "Testing application imports..."
python -c "from app.main import app; print('App imports successfully!')"

echo ""
echo "Testing database connection..."
python -c "
from app.database import engine
from sqlalchemy import text
try:
    with engine.connect() as conn:
        result = conn.execute(text('SELECT 1'))
        print('Database connection: OK')
except Exception as e:
    print(f'Database connection failed: {e}')
"

echo ""
echo "Initializing database tables..."
python scripts/init_db.py

echo ""
echo "Starting test server (press Ctrl+C to stop)..."
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
sleep 3

echo ""
echo "Testing API endpoints..."
curl -s http://127.0.0.1:8000/ | head -1
curl -s http://127.0.0.1:8000/health | head -1
curl -s http://127.0.0.1:8000/docs | head -5

echo ""
echo "Test complete!"
pkill -f "uvicorn app.main:app"
