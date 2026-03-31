#!/bin/bash
# Fix users in database

cd ~/securejob
source venv/bin/activate

python3 << 'EOF'
from app.database import SessionLocal
from app.models.user import User
from sqlalchemy import text

db = SessionLocal()

# Update admin email and activate
admin = db.query(User).filter(User.email == "admin@securejob.local").first()
if admin:
    admin.email = "admin@securejob.com"
    admin.is_active = True
    admin.is_email_verified = True
    print(f"Updated admin: {admin.email}")

# Activate test user
test_user = db.query(User).filter(User.email == "test@example.com").first()
if test_user:
    test_user.is_active = True
    test_user.is_email_verified = True
    print(f"Activated test user: {test_user.email}")

db.commit()
db.close()
print("Done!")
EOF
