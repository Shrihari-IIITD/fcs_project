#!/bin/bash
# Quick test of database connection and app startup

cd /home/iiitd/securejob
source venv/bin/activate

echo "=== Testing Database Connection ==="
python << 'PYEOF'
from app.database import engine
from sqlalchemy import text
try:
    with engine.connect() as conn:
        result = conn.execute(text('SELECT 1'))
        print('Database connection: SUCCESS')
except Exception as e:
    print(f'Database connection: FAILED - {e}')
PYEOF

echo ""
echo "=== Testing API Import ==="
python << 'PYEOF'
try:
    from app.main import app
    print('API import: SUCCESS')
except Exception as e:
    print(f'API import: FAILED - {e}')
PYEOF
