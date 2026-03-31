#!/bin/bash
# Full API test suite

echo "==============================================="
echo "  Secure Job Search Platform - API Tests"
echo "==============================================="
echo ""

# Test 1: Root endpoint
echo "[1] Root endpoint"
curl -sk https://127.0.0.1/ | python3 -m json.tool
echo ""

# Test 2: Login test user
echo "[2] Login test user"
RESPONSE=$(curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test@123!"}')
echo "$RESPONSE" | python3 -m json.tool
USER_TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)
echo ""

# Test 3: Login admin
echo "[3] Login admin"
RESPONSE=$(curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@securejob.com","password":"Admin@123!"}')
echo "$RESPONSE" | python3 -m json.tool
ADMIN_TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)
echo ""

# Test 4: Create profile
echo "[4] Create profile for test user"
curl -sk https://127.0.0.1/api/v1/profile/ \
  -X POST \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $USER_TOKEN" \
  -d '{
    "headline": "Software Developer",
    "bio": "Experienced developer",
    "location": "New Delhi",
    "website": "https://example.com"
  }' | python3 -m json.tool
echo ""

# Test 5: Get profile
echo "[5] Get profile"
curl -sk https://127.0.0.1/api/v1/profile/me \
  -H "Authorization: Bearer $USER_TOKEN" | python3 -m json.tool
echo ""

# Test 6: Admin - get users
echo "[6] Admin - Get all users"
curl -sk https://127.0.0.1/api/v1/admin/users \
  -H "Authorization: Bearer $ADMIN_TOKEN" | python3 -m json.tool
echo ""

# Test 7: Admin - get audit logs
echo "[7] Admin - Get audit logs"
curl -sk https://127.0.0.1/api/v1/admin/audit-logs \
  -H "Authorization: Bearer $ADMIN_TOKEN" | python3 -m json.tool
echo ""

echo "==============================================="
echo "  All tests completed!"
echo "==============================================="
