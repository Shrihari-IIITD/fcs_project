#!/bin/bash
# Deployment script for Secure Job Search Platform on Ubuntu VM
# Run as: bash deploy.sh

set -e

echo "=========================================="
echo "Secure Job Search Platform - Deployment"
echo "Milestone 2 - February 2026"
echo "=========================================="

# Configuration
APP_DIR="/home/iiitd/securejob"
VENV_DIR="$APP_DIR/venv"
DB_NAME="securejob_db"
DB_USER="securejob_user"
DB_PASS="SecureJob@2026!"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "\n${YELLOW}[1/8] Creating application directory...${NC}"
mkdir -p $APP_DIR/uploads
mkdir -p $APP_DIR/logs

echo -e "\n${YELLOW}[2/8] Setting up Python virtual environment...${NC}"
cd $APP_DIR
python3 -m venv venv
source venv/bin/activate

echo -e "\n${YELLOW}[3/8] Installing Python dependencies...${NC}"
pip install --upgrade pip
pip install -r requirements.txt

echo -e "\n${YELLOW}[4/8] Configuring PostgreSQL database...${NC}"
sudo -u postgres psql << EOF
-- Create database if not exists
SELECT 'CREATE DATABASE $DB_NAME' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$DB_NAME')\gexec

-- Create user if not exists
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = '$DB_USER') THEN
        CREATE USER $DB_USER WITH PASSWORD '$DB_PASS';
    END IF;
END
\$\$;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;
ALTER DATABASE $DB_NAME OWNER TO $DB_USER;
EOF

echo -e "${GREEN}Database configured successfully!${NC}"

echo -e "\n${YELLOW}[5/8] Creating environment file...${NC}"
cat > $APP_DIR/.env << EOF
# Database
DATABASE_URL=postgresql://$DB_USER:$DB_PASS@localhost:5432/$DB_NAME

# Security (Generate new keys for production!)
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
RESUME_ENCRYPTION_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")

# Application
DEBUG=False
UPLOAD_DIR=$APP_DIR/uploads

# OTP Settings
OTP_EXPIRY_MINUTES=5
OTP_LENGTH=6
EOF

echo -e "${GREEN}Environment file created!${NC}"

echo -e "\n${YELLOW}[6/8] Initializing database tables...${NC}"
cd $APP_DIR
source venv/bin/activate
python scripts/init_db.py

echo -e "\n${YELLOW}[7/8] Creating systemd service...${NC}"
sudo tee /etc/systemd/system/securejob.service > /dev/null << EOF
[Unit]
Description=Secure Job Search Platform
After=network.target postgresql.service

[Service]
User=iiitd
Group=iiitd
WorkingDirectory=$APP_DIR
Environment="PATH=$VENV_DIR/bin"
EnvironmentFile=$APP_DIR/.env
ExecStart=$VENV_DIR/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable securejob
sudo systemctl restart securejob

echo -e "${GREEN}Systemd service created and started!${NC}"

echo -e "\n${YELLOW}[8/8] Configuring Nginx...${NC}"
sudo tee /etc/nginx/sites-available/securejob > /dev/null << 'EOF'
# Redirect HTTP to HTTPS
server {
    listen 80;
    server_name 192.168.2.235;
    return 301 https://$host$request_uri;
}

# HTTPS Server
server {
    listen 443 ssl;
    server_name 192.168.2.235;

    ssl_certificate /etc/nginx/ssl/securejob.crt;
    ssl_certificate_key /etc/nginx/ssl/securejob.key;
    
    # SSL Security Settings
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers on;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # Security Headers
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

    # API Location
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # Timeouts for larger file uploads
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # File upload size limit
    client_max_body_size 10M;
}
EOF

# Enable site
sudo ln -sf /etc/nginx/sites-available/securejob /etc/nginx/sites-enabled/securejob

# Test and reload nginx
sudo nginx -t && sudo systemctl reload nginx

echo -e "\n${GREEN}=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo -e "${NC}"
echo "Application URL: https://192.168.2.235"
echo "API Documentation: https://192.168.2.235/docs"
echo ""
echo "Default Admin Credentials:"
echo "  Email: admin@securejob.local"
echo "  Password: Admin@123!"
echo ""
echo "Services Status:"
sudo systemctl status securejob --no-pager | head -5
sudo systemctl status nginx --no-pager | head -5
echo ""
echo -e "${YELLOW}Remember to change the admin password!${NC}"
