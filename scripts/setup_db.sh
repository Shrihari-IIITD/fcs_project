#!/bin/bash
# Database setup script

# Create database
sudo -u postgres psql -c "CREATE DATABASE securejob_db;" 2>/dev/null || echo "Database may already exist"

# Create user
sudo -u postgres psql -c "CREATE USER securejob_user WITH PASSWORD 'SecureJob2026';" 2>/dev/null || echo "User may already exist"

# Grant privileges
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE securejob_db TO securejob_user;"
sudo -u postgres psql -c "ALTER DATABASE securejob_db OWNER TO securejob_user;"

# Grant schema permissions
sudo -u postgres psql -d securejob_db -c "GRANT ALL ON SCHEMA public TO securejob_user;"

echo "Database setup complete!"
