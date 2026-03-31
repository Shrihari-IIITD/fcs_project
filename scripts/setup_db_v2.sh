#!/bin/bash
# Database setup - run with sudo or as postgres user

sudo -u postgres psql << 'EOF'
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_user WHERE usename = 'securejob_user') THEN
        CREATE USER securejob_user WITH PASSWORD 'SecureJob2026';
    ELSE
        ALTER USER securejob_user WITH PASSWORD 'SecureJob2026';
    END IF;
END
$$;

SELECT 'CREATE DATABASE securejob_db OWNER securejob_user' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'securejob_db')\gexec

GRANT ALL PRIVILEGES ON DATABASE securejob_db TO securejob_user;
\c securejob_db
GRANT ALL ON SCHEMA public TO securejob_user;
EOF

echo "Database setup complete!"
