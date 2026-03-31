"""
Database initialization and admin user creation script
Run this after setting up PostgreSQL
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.models.user import User, UserRole
from app.utils.security import PasswordManager


def create_admin_user(email: str, password: str):
    """Create initial admin user"""
    db = SessionLocal()
    
    try:
        # Check if admin already exists
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print(f"User with email {email} already exists")
            return
        
        # Create admin user
        admin = User(
            email=email,
            hashed_password=PasswordManager.hash_password(password),
            is_active=True,
            is_verified=True,
            email_verified=True,
            role=UserRole.ADMIN
        )
        
        db.add(admin)
        db.commit()
        print(f"Admin user created: {email}")
        
    finally:
        db.close()


def main():
    print("Initializing database...")
    init_db()
    print("Database tables created successfully!")
    
    # Create default admin user
    print("\nCreating admin user...")
    create_admin_user(
        email="admin@securejob.local",
        password="Admin@123!"
    )
    
    print("\n" + "="*50)
    print("Database initialization complete!")
    print("="*50)
    print("\nDefault admin credentials:")
    print("  Email: admin@securejob.local")
    print("  Password: Admin@123!")
    print("\nPlease change the admin password after first login!")


if __name__ == "__main__":
    main()
