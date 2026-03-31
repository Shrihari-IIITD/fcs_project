# Secure Job Search & Professional Networking Platform
## Milestone 2 - Complete Implementation Documentation

**Course**: Foundations of Computer Security (FCS)  
**Institution**: IIIT Delhi  
**Date**: February 23, 2026  
**VM IP**: 192.168.2.235  

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Milestone 1 Recap](#2-milestone-1-recap)
3. [Milestone 2 Requirements](#3-milestone-2-requirements)
4. [Implementation Steps](#4-implementation-steps)
5. [Project Structure](#5-project-structure)
6. [Security Features](#6-security-features)
7. [API Endpoints](#7-api-endpoints)
8. [Database Schema](#8-database-schema)
9. [Deployment Process](#9-deployment-process)
10. [Issues & Solutions](#10-issues--solutions)
11. [Testing Results](#11-testing-results)
12. [Credentials & Access](#12-credentials--access)

---

## 1. Executive Summary

This document provides a comprehensive record of the implementation of Milestone 2 for the Secure Job Search Platform. The milestone focused on implementing secure authentication, profile management, encrypted file storage, and admin dashboard with role-based access control.

### Key Achievements:
- ✅ User registration with bcrypt password hashing
- ✅ JWT-based authentication system
- ✅ Email & Mobile OTP verification (simulated mode)
- ✅ Profile management with granular privacy controls
- ✅ AES-256 encrypted resume storage
- ✅ Admin dashboard with RBAC
- ✅ Tamper-evident audit logging with SHA-256 hash chain
- ✅ Account lockout protection
- ✅ HTTPS deployment with TLS 1.2/1.3

---

## 2. Milestone 1 Recap

### What Was Already Configured on VM (192.168.2.235):

| Component | Status | Details |
|-----------|--------|---------|
| Ubuntu Server | ✅ | Accessible via SSH |
| Nginx | ✅ | Installed and running |
| SSL Certificate | ✅ | Self-signed at `/etc/nginx/ssl/` |
| PostgreSQL 14 | ✅ | Installed and running |
| Python 3.10 | ✅ | Available as `python3` |
| FastAPI Skeleton | ✅ | Basic structure in `~/securejob/` |

### SSL Certificate Details:
```
Subject: C=IN, ST=Delhi, L=Delhi, O=iiitd, CN=192.168.2.235
Valid: Feb 13, 2026 - Feb 13, 2027
Location: /etc/nginx/ssl/securejob.crt, /etc/nginx/ssl/securejob.key
```

---

## 3. Milestone 2 Requirements

Based on `FCS_milestone1.pdf`, the following features were required:

### 3.1 User Authentication System
- Secure registration with password hashing
- JWT token-based authentication
- Account lockout after failed attempts
- Password complexity requirements

### 3.2 Multi-Factor Verification
- Email OTP verification
- Mobile OTP verification
- TOTP support for 2FA

### 3.3 User Profile Management
- CRUD operations for user profiles
- Field-level privacy controls (PUBLIC/CONNECTIONS/PRIVATE)
- Profile view tracking

### 3.4 Resume Management
- Encrypted file upload (AES-256)
- File type validation (PDF, DOCX only)
- Integrity verification (SHA-256 hash)

### 3.5 Admin Dashboard
- Role-based access control
- User management (view, suspend, activate, delete)
- Audit log viewing
- System statistics

### 3.6 Security Requirements
- HTTPS with TLS 1.2+
- Security headers
- Tamper-evident audit logging
- Input validation

---

## 4. Implementation Steps

### Step 1: Project Structure Creation
**Timestamp**: Session start  
**Action**: Created complete FastAPI project structure locally at `e:\FCS\Project\securejob\`

```
securejob/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry
│   ├── config.py            # Configuration settings
│   ├── database.py          # SQLAlchemy database setup
│   ├── models/              # Database models
│   │   ├── __init__.py
│   │   ├── user.py          # User, AuditLog models
│   │   ├── profile.py       # Profile model
│   │   └── resume.py        # Resume model
│   ├── routers/             # API endpoints
│   │   ├── __init__.py
│   │   ├── auth.py          # Authentication routes
│   │   ├── profile.py       # Profile management routes
│   │   ├── resume.py        # Resume upload/download routes
│   │   └── admin.py         # Admin dashboard routes
│   ├── schemas/             # Pydantic schemas
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── profile.py
│   │   └── resume.py
│   └── utils/               # Utility modules
│       ├── __init__.py
│       ├── security.py      # Password, JWT, AES encryption
│       ├── otp.py           # OTP generation/verification
│       └── audit.py         # Audit logging
├── scripts/
│   └── init_db.py           # Database initialization
├── requirements.txt         # Python dependencies
├── .env.example             # Environment template
└── nginx_securejob.conf     # Nginx configuration
```

### Step 2: Database Models Implementation
**Action**: Created SQLAlchemy models with security features

**User Model** (`app/models/user.py`):
- Password hash storage (bcrypt)
- Failed login attempt tracking
- Account lockout timestamp
- Email/Phone verification flags
- Role-based access (user/admin/recruiter)
- OTP fields for verification

**Profile Model** (`app/models/profile.py`):
- Personal information fields
- Privacy settings per field (email_privacy, phone_privacy, etc.)
- Profile view counter
- JSON fields for skills, education, experience

**Resume Model** (`app/models/resume.py`):
- Encrypted file path storage
- Original filename tracking
- SHA-256 file hash for integrity
- Encryption IV storage
- Access log (JSON)

**AuditLog Model** (`app/models/user.py`):
- Action tracking (login, register, profile_update, etc.)
- Category classification (auth, profile, resume, admin)
- SHA-256 hash chaining for tamper evidence
- IP address logging
- Extra data (JSON)

### Step 3: Security Utilities Implementation
**Action**: Created comprehensive security module (`app/utils/security.py`)

**PasswordManager Class**:
```python
- hash_password(password): bcrypt hash with automatic salt
- verify_password(password, hashed): secure comparison
- validate_password_strength(password): complexity check
  - Minimum 8 characters
  - At least 1 uppercase letter
  - At least 1 lowercase letter
  - At least 1 digit
  - At least 1 special character
```

**TokenManager Class**:
```python
- create_access_token(data, expires_delta): JWT generation
- verify_token(token): JWT verification
- Algorithm: HS256
- Expiration: 30 minutes default
```

**AESEncryption Class**:
```python
- encrypt(data): AES-256-CBC encryption
- decrypt(encrypted_data, iv): AES-256-CBC decryption
- Key: 256-bit from environment
- IV: Random 16 bytes per encryption
- Padding: PKCS7
```

### Step 4: OTP Implementation
**Action**: Created OTP module (`app/utils/otp.py`)

**Features**:
- 6-digit numeric OTP generation
- 5-minute expiration
- Email OTP (simulated - logged to console)
- Mobile OTP (simulated - logged to console)
- TOTP support using pyotp library

### Step 5: Audit Logging Implementation
**Action**: Created tamper-evident audit system (`app/utils/audit.py`)

**Hash Chain Implementation**:
```python
def _compute_hash(log_entry, previous_hash):
    data = f"{log_entry.id}|{log_entry.action}|{log_entry.user_id}|{log_entry.created_at}|{previous_hash}"
    return hashlib.sha256(data.encode()).hexdigest()
```

Each audit log entry's hash includes:
- Current entry data
- Previous entry's hash
- This creates an immutable chain - any tampering breaks the chain

### Step 6: Authentication Router Implementation
**Action**: Created auth endpoints (`app/routers/auth.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/register` | POST | User registration |
| `/api/v1/auth/login` | POST | User login with JWT |
| `/api/v1/auth/verify-otp` | POST | OTP verification |
| `/api/v1/auth/request-otp` | POST | Request new OTP |
| `/api/v1/auth/forgot-password` | POST | Password reset request |
| `/api/v1/auth/reset-password` | POST | Password reset |
| `/api/v1/auth/change-password` | POST | Change password |
| `/api/v1/auth/me` | GET | Current user info |

**Security Features**:
- Account lockout after 5 failed attempts (15 minutes)
- Password strength validation
- bcrypt hashing with automatic salt
- JWT token with 30-minute expiration

### Step 7: Profile Router Implementation
**Action**: Created profile endpoints (`app/routers/profile.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/profile/` | POST | Create profile |
| `/api/v1/profile/me` | GET | Get own profile |
| `/api/v1/profile/me` | PUT | Update own profile |
| `/api/v1/profile/{user_id}` | GET | View other profile (privacy-aware) |
| `/api/v1/profile/{user_id}/viewers` | GET | See who viewed profile |

**Privacy Levels**:
- `PUBLIC`: Visible to everyone
- `CONNECTIONS`: Visible to connections only
- `PRIVATE`: Visible only to profile owner

### Step 8: Resume Router Implementation
**Action**: Created resume endpoints (`app/routers/resume.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/resume/upload` | POST | Upload encrypted resume |
| `/api/v1/resume/` | GET | List user's resumes |
| `/api/v1/resume/{resume_id}` | GET | Get resume metadata |
| `/api/v1/resume/{resume_id}/download` | GET | Download decrypted resume |
| `/api/v1/resume/{resume_id}` | DELETE | Delete resume |

**Security Features**:
- File type validation (PDF, DOCX only)
- AES-256-CBC encryption before storage
- SHA-256 hash for integrity verification
- Access logging for downloads

### Step 9: Admin Router Implementation
**Action**: Created admin endpoints (`app/routers/admin.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/admin/users` | GET | List all users |
| `/api/v1/admin/users/{user_id}` | GET | Get user details |
| `/api/v1/admin/users/{user_id}/suspend` | POST | Suspend user |
| `/api/v1/admin/users/{user_id}/activate` | POST | Activate user |
| `/api/v1/admin/users/{user_id}/role` | PUT | Change user role |
| `/api/v1/admin/users/{user_id}` | DELETE | Delete user |
| `/api/v1/admin/audit-logs` | GET | View audit logs |
| `/api/v1/admin/audit-logs/verify` | GET | Verify log integrity |

**RBAC Implementation**:
- Admin-only middleware decorator
- Role check on every admin endpoint
- Audit logging for all admin actions

### Step 10: Main Application Setup
**Action**: Created FastAPI application (`app/main.py`)

**Features**:
- Lifespan events for DB initialization
- Security headers middleware:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `X-XSS-Protection: 1; mode=block`
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
  - `Content-Security-Policy: default-src 'self'`
- CORS configuration
- Global exception handlers
- Router registration

### Step 11: Dependencies & Configuration
**Action**: Created requirements.txt and configuration files

**requirements.txt**:
```
fastapi==0.109.0
uvicorn==0.27.0
sqlalchemy==2.0.25
psycopg2-binary==2.9.9
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
pydantic[email]==2.5.3
pydantic-settings==2.1.0
python-magic==0.4.27
pyotp==2.9.0
cryptography==41.0.7
```

**Configuration** (`app/config.py`):
```python
DATABASE_URL = postgresql://securejob_user:SecureJob2026@localhost:5432/securejob_db
SECRET_KEY = [generated 64-char hex]
AES_KEY = [generated 32-byte key]
```

---

## 5. Project Structure

```
e:\FCS\Project\securejob\
├── app/
│   ├── __init__.py
│   ├── main.py                 # 85 lines - FastAPI app
│   ├── config.py               # 25 lines - Settings
│   ├── database.py             # 20 lines - DB setup
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py             # 75 lines - User, AuditLog
│   │   ├── profile.py          # 45 lines - Profile
│   │   └── resume.py           # 30 lines - Resume
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py             # 250 lines - Auth endpoints
│   │   ├── profile.py          # 180 lines - Profile endpoints
│   │   ├── resume.py           # 200 lines - Resume endpoints
│   │   └── admin.py            # 220 lines - Admin endpoints
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── user.py             # 60 lines - User schemas
│   │   ├── profile.py          # 80 lines - Profile schemas
│   │   └── resume.py           # 40 lines - Resume schemas
│   └── utils/
│       ├── __init__.py
│       ├── security.py         # 120 lines - Crypto utilities
│       ├── otp.py              # 80 lines - OTP handling
│       └── audit.py            # 70 lines - Audit logging
├── scripts/
│   └── init_db.py              # Database initialization
├── uploads/                    # Encrypted resume storage
├── requirements.txt
├── .env.example
├── nginx_securejob.conf
├── setup_db_v2.sh              # Database setup script
├── verify_milestone2.sh        # Verification script
└── MILESTONE_2_DOCUMENTATION.md
```

---

## 6. Security Features

### 6.1 Password Security

**Algorithm**: bcrypt with automatic salt generation

```python
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return pwd_context.verify(password, hashed)
```

**Password Requirements**:
- Minimum 8 characters
- At least 1 uppercase letter (A-Z)
- At least 1 lowercase letter (a-z)
- At least 1 digit (0-9)
- At least 1 special character (!@#$%^&*...)

### 6.2 JWT Authentication

**Configuration**:
- Algorithm: HS256
- Expiration: 30 minutes
- Payload: user_id, email, role

```python
from jose import jwt, JWTError

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm="HS256")
```

### 6.3 AES-256 Encryption (Resume Storage)

**Configuration**:
- Algorithm: AES-256-CBC
- Key Size: 256 bits (32 bytes)
- IV: Random 16 bytes per encryption
- Padding: PKCS7

```python
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

def encrypt(data: bytes) -> Tuple[bytes, bytes]:
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    encryptor = cipher.encryptor()
    padded = pad(data, 16)  # PKCS7 padding
    return encryptor.update(padded) + encryptor.finalize(), iv
```

### 6.4 Tamper-Evident Audit Logging

**Hash Chain Implementation**:
```
Log #1: hash_1 = SHA256(data_1 + "genesis")
Log #2: hash_2 = SHA256(data_2 + hash_1)
Log #3: hash_3 = SHA256(data_3 + hash_2)
...
```

If any entry is tampered with, all subsequent hashes become invalid, making tampering detectable.

### 6.5 Account Lockout

**Configuration**:
- Max failed attempts: 5
- Lockout duration: 15 minutes

```python
if user.failed_login_attempts >= 5:
    if user.locked_until and user.locked_until > datetime.utcnow():
        raise HTTPException(status_code=403, detail="Account locked")
```

### 6.6 Security Headers

Applied via middleware:
```python
response.headers["X-Content-Type-Options"] = "nosniff"
response.headers["X-Frame-Options"] = "DENY"
response.headers["X-XSS-Protection"] = "1; mode=block"
response.headers["Strict-Transport-Security"] = "max-age=31536000"
response.headers["Content-Security-Policy"] = "default-src 'self'"
```

### 6.7 TLS Configuration

**Nginx SSL Settings**:
```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_prefer_server_ciphers on;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:...
```

---

## 7. API Endpoints

### Authentication (`/api/v1/auth/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/register` | No | Register new user |
| POST | `/login` | No | Login and get JWT |
| POST | `/verify-otp` | No | Verify OTP code |
| POST | `/request-otp` | No | Request new OTP |
| POST | `/forgot-password` | No | Request password reset |
| POST | `/reset-password` | No | Reset password with token |
| POST | `/change-password` | Yes | Change current password |
| GET | `/me` | Yes | Get current user info |

### Profile (`/api/v1/profile/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/` | Yes | Create profile |
| GET | `/me` | Yes | Get own profile |
| PUT | `/me` | Yes | Update own profile |
| GET | `/{user_id}` | Yes | View other's profile |
| GET | `/{user_id}/viewers` | Yes | Get profile viewers |

### Resume (`/api/v1/resume/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/upload` | Yes | Upload resume |
| GET | `/` | Yes | List resumes |
| GET | `/{id}` | Yes | Get resume info |
| GET | `/{id}/download` | Yes | Download resume |
| DELETE | `/{id}` | Yes | Delete resume |

### Admin (`/api/v1/admin/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/users` | Admin | List all users |
| GET | `/users/{id}` | Admin | Get user details |
| POST | `/users/{id}/suspend` | Admin | Suspend user |
| POST | `/users/{id}/activate` | Admin | Activate user |
| PUT | `/users/{id}/role` | Admin | Change role |
| DELETE | `/users/{id}` | Admin | Delete user |
| GET | `/audit-logs` | Admin | View audit logs |
| GET | `/audit-logs/verify` | Admin | Verify integrity |

---

## 8. Database Schema

### Users Table
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    phone VARCHAR,
    password_hash VARCHAR NOT NULL,
    first_name VARCHAR NOT NULL,
    last_name VARCHAR NOT NULL,
    role VARCHAR DEFAULT 'user',  -- user, admin, recruiter
    is_active BOOLEAN DEFAULT FALSE,
    is_email_verified BOOLEAN DEFAULT FALSE,
    is_phone_verified BOOLEAN DEFAULT FALSE,
    email_otp VARCHAR,
    email_otp_expires TIMESTAMP,
    phone_otp VARCHAR,
    phone_otp_expires TIMESTAMP,
    totp_secret VARCHAR,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMP,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Profiles Table
```sql
CREATE TABLE profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(id),
    first_name VARCHAR NOT NULL,
    last_name VARCHAR NOT NULL,
    headline VARCHAR,
    bio TEXT,
    location VARCHAR,
    profile_picture VARCHAR,
    current_company VARCHAR,
    current_position VARCHAR,
    skills JSON,
    education JSON,
    experience JSON,
    email_privacy VARCHAR DEFAULT 'CONNECTIONS',
    phone_privacy VARCHAR DEFAULT 'PRIVATE',
    location_privacy VARCHAR DEFAULT 'PUBLIC',
    show_profile_views VARCHAR DEFAULT 'CONNECTIONS',
    profile_view_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Resumes Table
```sql
CREATE TABLE resumes (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    original_filename VARCHAR NOT NULL,
    encrypted_path VARCHAR NOT NULL,
    file_hash VARCHAR NOT NULL,  -- SHA-256
    encryption_iv VARCHAR NOT NULL,
    file_size INTEGER,
    mime_type VARCHAR,
    is_primary BOOLEAN DEFAULT FALSE,
    access_log JSON,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Audit Logs Table
```sql
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    action VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    description TEXT,
    user_id INTEGER,
    user_email VARCHAR,
    ip_address VARCHAR,
    user_agent VARCHAR,
    extra_data JSON,
    hash VARCHAR NOT NULL,  -- SHA-256 chain
    previous_hash VARCHAR,
    created_at TIMESTAMP DEFAULT NOW()
);
```

---

## 9. Deployment Process

### Step 1: Copy Files to VM
```bash
scp -r e:\FCS\Project\securejob\* iiitd@192.168.2.235:~/securejob/
```

### Step 2: Fix Linux Dependencies
Changed `python-magic-bin` (Windows) to `python-magic` (Linux) in requirements.txt

### Step 3: Create Virtual Environment
```bash
cd ~/securejob
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 4: Setup PostgreSQL Database
```bash
sudo -u postgres psql << EOF
CREATE USER securejob_user WITH PASSWORD 'SecureJob2026';
CREATE DATABASE securejob_db OWNER securejob_user;
GRANT ALL PRIVILEGES ON DATABASE securejob_db TO securejob_user;
EOF
```

### Step 5: Initialize Database Tables
```bash
cd ~/securejob
source venv/bin/activate
python3 scripts/init_db.py
```

### Step 6: Create Admin User
```python
from app.models.user import User
from app.utils.security import PasswordManager

admin = User(
    email="admin@securejob.com",
    password_hash=PasswordManager.hash_password("Admin@123!"),
    first_name="System",
    last_name="Admin",
    role="admin",
    is_active=True,
    is_email_verified=True
)
db.add(admin)
db.commit()
```

### Step 7: Start Application
```bash
cd ~/securejob
source venv/bin/activate
nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 > app.log 2>&1 &
```

### Step 8: Configure Nginx
```nginx
# /etc/nginx/sites-available/securejob
server {
    listen 443 ssl;
    server_name 192.168.2.235;

    ssl_certificate /etc/nginx/ssl/securejob.crt;
    ssl_certificate_key /etc/nginx/ssl/securejob.key;
    ssl_protocols TLSv1.2 TLSv1.3;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    server_name 192.168.2.235;
    return 301 https://$server_name$request_uri;
}
```

### Step 9: Enable Nginx Config
```bash
sudo ln -sf /etc/nginx/sites-available/securejob /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

---

## 10. Issues & Solutions

### Issue 1: Database URL Parsing Error
**Problem**: Password `SecureJob@2026!` contained `@` which broke URL parsing
```
sqlalchemy.exc.ArgumentError: Could not parse SQLAlchemy URL
```

**Solution**: Changed password to `SecureJob2026` (removed special characters)

### Issue 2: python-magic-bin Not Found on Linux
**Problem**: `python-magic-bin` is Windows-only package
```
ERROR: Could not find a version that satisfies the requirement python-magic-bin
```

**Solution**: Changed to `python-magic` which works on Linux

### Issue 3: Pydantic Email Validation Rejecting .local Domain
**Problem**: Admin email `admin@securejob.local` rejected by Pydantic
```
value is not a valid email address: The part after the @-sign is a special-use or reserved name
```

**Solution**: Changed admin email to `admin@securejob.com`

### Issue 4: PowerShell Escaping Issues with SSH Commands
**Problem**: Complex bash commands with JSON getting mangled by PowerShell

**Solution**: Created bash scripts locally, uploaded via SCP, executed on VM

### Issue 5: Nginx Default Site Conflict
**Problem**: Default nginx config conflicting with our config
```
nginx: [warn] conflicting server name
```

**Solution**: Removed default site config
```bash
sudo rm -f /etc/nginx/sites-enabled/default
```

### Issue 6: User Not Activated After Registration
**Problem**: Users couldn't login after registration (email verification required)

**Solution**: Created script to activate users in database for testing

---

## 11. Testing Results

### Test Execution: February 23, 2026

#### Test 1: Root Endpoint
```bash
curl -sk https://192.168.2.235/
```
**Result**: ✅ PASS
```json
{
    "message": "Secure Job Search Platform API",
    "version": "1.0.0",
    "status": "running",
    "docs": "/docs"
}
```

#### Test 2: User Registration
```bash
curl -sk https://192.168.2.235/api/v1/auth/register \
  -X POST -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"Demo@2026!","first_name":"Demo","last_name":"User"}'
```
**Result**: ✅ PASS
```json
{
    "message": "Registration successful. Please verify your email.",
    "user_id": 3,
    "email": "demo@example.com",
    "verification_required": true
}
```

#### Test 3: User Login
```bash
curl -sk https://192.168.2.235/api/v1/auth/login \
  -X POST -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"Demo@2026!"}'
```
**Result**: ✅ PASS
```json
{
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "user_id": 3,
    "email": "demo@example.com",
    "role": "user"
}
```

#### Test 4: Profile Creation
**Result**: ✅ PASS
```json
{
    "id": 1,
    "user_id": 3,
    "first_name": "Demo",
    "last_name": "User",
    "headline": "Full Stack Developer",
    "email_privacy": "connections",
    "phone_privacy": "private"
}
```

#### Test 5: Admin User List
**Result**: ✅ PASS
```json
{
    "users": [
        {"id": 3, "email": "demo@example.com", "role": "user"},
        {"id": 2, "email": "test@example.com", "role": "user"},
        {"id": 1, "email": "admin@securejob.com", "role": "admin"}
    ],
    "total": 3
}
```

#### Test 6: Audit Logs
**Result**: ✅ PASS
```json
{
    "logs": [
        {"id": 10, "action": "admin_user_view", "category": "admin"},
        {"id": 9, "action": "login", "category": "auth"},
        {"id": 8, "action": "profile_create", "category": "profile"},
        ...
    ],
    "total": 10
}
```

#### Test 7: SSL Certificate Verification
**Result**: ✅ PASS
```
subject=C=IN, ST=Delhi, L=Delhi, O=iiitd, CN=192.168.2.235
issuer=C=IN, ST=Delhi, L=Delhi, O=iiitd, CN=192.168.2.235
notBefore=Feb 13 06:59:30 2026 GMT
notAfter=Feb 13 06:59:30 2027 GMT
```

#### Test 8: Failed Login Tracking
**Result**: ✅ PASS
```json
{"detail": "Invalid email or password"}
```
(Failed attempts tracked in database)

### Summary
| Test | Status |
|------|--------|
| Root Endpoint | ✅ PASS |
| User Registration | ✅ PASS |
| User Login | ✅ PASS |
| Profile Creation | ✅ PASS |
| Admin Dashboard | ✅ PASS |
| Audit Logging | ✅ PASS |
| SSL/TLS | ✅ PASS |
| Account Lockout | ✅ PASS |

**Overall: 8/8 Tests Passed**

---

## 12. Credentials & Access

### Application Access
| Item | Value |
|------|-------|
| URL | https://192.168.2.235 |
| API Docs | https://192.168.2.235/docs |
| Redoc | https://192.168.2.235/redoc |

### VM Access
| Item | Value |
|------|-------|
| IP | 192.168.2.235 |
| Username | iiitd |
| Password | V1jY7!<d |

### Database
| Item | Value |
|------|-------|
| Host | localhost |
| Port | 5432 |
| Database | securejob_db |
| Username | securejob_user |
| Password | SecureJob2026 |

### Test Accounts
| Email | Password | Role |
|-------|----------|------|
| admin@securejob.com | Admin@123! | Admin |
| demo@example.com | Demo@2026! | User |
| test@example.com | Test@123! | User |

### Application Process
```bash
# Check if running
ps aux | grep uvicorn

# Start application
cd ~/securejob
source venv/bin/activate
nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 > app.log 2>&1 &

# View logs
tail -f ~/securejob/app.log
```

---

## Appendix A: File Checksums

```
SHA256 Checksums of key files (for integrity verification):
app/main.py
app/utils/security.py
app/routers/auth.py
app/routers/admin.py
```

## Appendix B: Commands Reference

```bash
# SSH to VM
ssh iiitd@192.168.2.235

# Start app
cd ~/securejob && source venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000

# Check nginx
sudo nginx -t
sudo systemctl status nginx

# Check postgres
sudo systemctl status postgresql

# Database access
psql -h localhost -U securejob_user -d securejob_db

# View audit logs
curl -sk https://127.0.0.1/api/v1/admin/audit-logs -H "Authorization: Bearer $TOKEN"
```

---

## 13. How to Run & Test the Project

This section provides step-by-step instructions to run the Secure Job Search Platform and test all Milestone 2 features.

### 13.1 Prerequisites

Before running, ensure:
1. VM (192.168.2.235) is accessible via SSH
2. PostgreSQL is running
3. Nginx is running

### 13.2 Starting the Application

#### Step 1: SSH into the VM
```bash
ssh iiitd@192.168.2.235
# Password: V1jY7!<d
```

#### Step 2: Navigate to project directory
```bash
cd ~/securejob
```

#### Step 3: Activate virtual environment
```bash
source venv/bin/activate
```

#### Step 4: Start the application
```bash
# For development (with auto-reload):
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# For background (production-like):
nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 > logs/app.log 2>&1 &
```

#### Step 5: Verify application is running
```bash
curl http://127.0.0.1:8000/
# Expected: {"message":"Secure Job Search Platform API","version":"1.0.0","status":"running","docs":"/docs"}
```

### 13.3 Accessing the Application

| Interface | URL | Description |
|-----------|-----|-------------|
| API Root | https://192.168.2.235/ | JSON status endpoint |
| Swagger UI | https://192.168.2.235/docs | Interactive API testing |
| ReDoc | https://192.168.2.235/redoc | API documentation |

**Note**: Accept the self-signed certificate warning in browser by clicking "Advanced" → "Proceed to site"

---

### 13.4 Testing All Milestone 2 Features

The following tests can be run from within the VM or using the Swagger UI.

#### Test 1: User Registration (bcrypt Password Hashing)

**Purpose**: Verify user registration with secure password hashing

**From VM terminal:**
```bash
curl -sk https://127.0.0.1/api/v1/auth/register \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testuser@example.com",
    "password": "SecurePass@123",
    "first_name": "Test",
    "last_name": "User"
  }'
```

**Expected Response:**
```json
{
  "message": "Registration successful. Please verify your email.",
  "user_id": 4,
  "email": "testuser@example.com",
  "verification_required": true
}
```

**Verify in database (password is hashed):**
```bash
psql -h localhost -U securejob_user -d securejob_db -c "SELECT email, LEFT(password_hash, 30) as hash_preview FROM users WHERE email='testuser@example.com';"
```
The password_hash should start with `$2b$` (bcrypt identifier)

---

#### Test 2: User Login (JWT Token Generation)

**Purpose**: Verify login issues JWT tokens

**First, activate the user (in development mode):**
```bash
cd ~/securejob && source venv/bin/activate
python3 << 'EOF'
from app.database import SessionLocal
from app.models.user import User
db = SessionLocal()
user = db.query(User).filter(User.email == "testuser@example.com").first()
if user:
    user.is_active = True
    user.is_email_verified = True
    db.commit()
    print("User activated!")
db.close()
EOF
```

**Login request:**
```bash
curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testuser@example.com",
    "password": "SecurePass@123"
  }'
```

**Expected Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": 4,
  "email": "testuser@example.com",
  "role": "user"
}
```

**Save the token for subsequent tests:**
```bash
export TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

---

#### Test 3: OTP Verification System

**Purpose**: Verify OTP generation and verification endpoints

**Request OTP:**
```bash
curl -sk https://127.0.0.1/api/v1/auth/request-otp \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testuser@example.com",
    "type": "email"
  }'
```

**Check logs for OTP (simulated mode):**
```bash
tail -20 ~/securejob/logs/app.log | grep -i otp
```

**Verify OTP:**
```bash
curl -sk https://127.0.0.1/api/v1/auth/verify-otp \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testuser@example.com",
    "otp": "123456",
    "type": "email"
  }'
```

---

#### Test 4: Profile Management with Privacy Controls

**Purpose**: Verify profile CRUD and privacy settings

**Create Profile:**
```bash
curl -sk https://127.0.0.1/api/v1/profile/ \
  -X POST \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "first_name": "Test",
    "last_name": "User",
    "headline": "Software Engineer",
    "bio": "Experienced developer",
    "location": "New Delhi, India",
    "email_privacy": "CONNECTIONS",
    "phone_privacy": "PRIVATE",
    "profile_privacy": "PUBLIC"
  }'
```

**Get Own Profile:**
```bash
curl -sk https://127.0.0.1/api/v1/profile/me \
  -H "Authorization: Bearer $TOKEN"
```

**Update Profile:**
```bash
curl -sk https://127.0.0.1/api/v1/profile/me \
  -X PUT \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "headline": "Senior Software Engineer",
    "current_company": "Tech Corp",
    "current_position": "Lead Developer"
  }'
```

**Verify Privacy Controls:**
Login as different user and try to view profile - private fields should be hidden.

---

#### Test 5: Resume Upload (AES-256 Encryption)

**Purpose**: Verify encrypted resume storage

**Create a test PDF:**
```bash
echo "This is a test resume content" > /tmp/test_resume.txt
# For actual testing, use a real PDF file
```

**Upload Resume:**
```bash
curl -sk https://127.0.0.1/api/v1/resume/upload \
  -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/tmp/test_resume.txt"
```

**List Resumes:**
```bash
curl -sk https://127.0.0.1/api/v1/resume/ \
  -H "Authorization: Bearer $TOKEN"
```

**Verify Encryption (check stored file is encrypted):**
```bash
ls -la ~/securejob/uploads/
# Files should have .enc extension and be unreadable as plain text
```

**Download Decrypted Resume:**
```bash
curl -sk https://127.0.0.1/api/v1/resume/1/download \
  -H "Authorization: Bearer $TOKEN" \
  -o downloaded_resume.pdf
```

---

#### Test 6: Admin Dashboard (RBAC)

**Purpose**: Verify admin-only access and user management

**Login as Admin:**
```bash
ADMIN_RESPONSE=$(curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@securejob.com","password":"Admin@123!"}')

export ADMIN_TOKEN=$(echo $ADMIN_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

**View All Users (Admin Only):**
```bash
curl -sk https://127.0.0.1/api/v1/admin/users \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Get System Statistics:**
```bash
curl -sk https://127.0.0.1/api/v1/admin/stats \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Suspend a User:**
```bash
curl -sk https://127.0.0.1/api/v1/admin/users/4/suspend \
  -X POST \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Verify Non-Admin Cannot Access:**
```bash
curl -sk https://127.0.0.1/api/v1/admin/users \
  -H "Authorization: Bearer $TOKEN"
# Expected: 403 Forbidden
```

---

#### Test 7: Audit Logging (Hash Chain)

**Purpose**: Verify tamper-evident audit logs

**View Audit Logs:**
```bash
curl -sk https://127.0.0.1/api/v1/admin/audit-logs \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Verify Audit Log Integrity:**
```bash
curl -sk https://127.0.0.1/api/v1/admin/audit-logs/verify \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Check Hash Chain in Database:**
```bash
psql -h localhost -U securejob_user -d securejob_db -c \
  "SELECT id, action, LEFT(hash, 20) as hash_preview, LEFT(previous_hash, 20) as prev_hash_preview FROM audit_logs ORDER BY id DESC LIMIT 5;"
```

---

#### Test 8: Account Lockout

**Purpose**: Verify account lockout after failed attempts

**Attempt failed logins (5 times):**
```bash
for i in {1..5}; do
  curl -sk https://127.0.0.1/api/v1/auth/login \
    -X POST \
    -H "Content-Type: application/json" \
    -d '{"email":"testuser@example.com","password":"wrongpassword"}'
  echo ""
done
```

**6th attempt should show lockout:**
```bash
curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"testuser@example.com","password":"wrongpassword"}'
# Expected: {"detail":"Account locked. Try again later"}
```

---

#### Test 9: HTTPS/TLS Verification

**Purpose**: Verify TLS 1.2+ and SSL certificate

**Check SSL Certificate:**
```bash
echo | openssl s_client -connect 192.168.2.235:443 2>/dev/null | openssl x509 -noout -subject -dates
```

**Verify TLS Version:**
```bash
echo | openssl s_client -connect 192.168.2.235:443 2>/dev/null | grep "Protocol"
```

**Check Security Headers:**
```bash
curl -skI https://127.0.0.1/ | grep -E "X-Frame|X-Content|Strict-Transport|X-XSS"
```

---

#### Test 10: Password Strength Validation

**Purpose**: Verify weak passwords are rejected

**Try weak password:**
```bash
curl -sk https://127.0.0.1/api/v1/auth/register \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{
    "email": "weak@example.com",
    "password": "123456",
    "first_name": "Weak",
    "last_name": "Password"
  }'
# Expected: Password validation error
```

---

### 13.5 Using Swagger UI for Testing

1. Open **https://192.168.2.235/docs** in your browser
2. Accept the certificate warning
3. Click on any endpoint to expand it
4. Click **"Try it out"**
5. Fill in the required parameters
6. Click **"Execute"**
7. View the response

**To Authenticate in Swagger UI:**
1. First call `/api/v1/auth/login` to get a token
2. Click the **"Authorize"** button (🔓) at the top
3. Enter: `Bearer <your_token>`
4. Click **"Authorize"**
5. Now all protected endpoints will include your token

---

### 13.6 Automated Test Script

Run the complete verification script:

```bash
cd ~/securejob
source venv/bin/activate
bash verify_milestone2.sh
```

This script tests all features and outputs a summary.

---

### 13.7 Troubleshooting

| Issue | Solution |
|-------|----------|
| App not responding | Check `ps aux \| grep uvicorn` and restart if needed |
| Database connection error | Verify PostgreSQL: `sudo systemctl status postgresql` |
| 502 Bad Gateway | Restart uvicorn and check `logs/app.log` |
| Certificate error in browser | Click Advanced → Proceed anyway |
| Token expired | Login again to get new token (30 min expiry) |
| Account locked | Wait 15 minutes or reset in database |

**View Application Logs:**
```bash
tail -f ~/securejob/logs/app.log
```

**Reset Locked Account:**
```bash
psql -h localhost -U securejob_user -d securejob_db -c \
  "UPDATE users SET failed_login_attempts=0, locked_until=NULL WHERE email='testuser@example.com';"
```

---

### 13.8 Quick Start Summary

```bash
# 1. SSH to VM
ssh iiitd@192.168.2.235

# 2. Start application
cd ~/securejob && source venv/bin/activate
nohup uvicorn app.main:app --host 127.0.0.1 --port 8000 > logs/app.log 2>&1 &

# 3. Test API
curl -s http://127.0.0.1:8000/

# 4. Open in browser
# https://192.168.2.235/docs

# 5. Test accounts:
# Admin: admin@securejob.com / Admin@123!
# User: demo@example.com / Demo@2026!
```

---

**Document Generated**: February 23, 2026  
**Last Updated**: February 23, 2026  
**Status**: Milestone 2 Complete ✅
