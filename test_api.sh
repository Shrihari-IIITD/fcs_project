#!/bin/bash
# Test API endpoints

echo "=== Testing API Endpoints ==="
echo ""

# Test root
echo "1. Root endpoint:"
curl -sk https://127.0.0.1/
echo ""
echo ""

# Test register
echo "2. User registration:"
curl -sk https://127.0.0.1/api/v1/auth/register \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test@123!","first_name":"Test","last_name":"User"}'
echo ""
echo ""

# Test login
echo "3. Admin login:"
RESPONSE=$(curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@securejob.local","password":"Admin@123!"}')
echo "$RESPONSE"
echo ""

# Extract token
TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('access_token',''))" 2>/dev/null)

if [ -n "$TOKEN" ]; then
  echo ""
  echo "4. Get current user profile (with token):"
  curl -sk https://127.0.0.1/api/v1/profile/me \
    -H "Authorization: Bearer $TOKEN"
  echo ""
fi

echo ""
echo "=== Tests Complete ==="
