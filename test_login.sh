#!/bin/bash
# Test login with test user

echo "Login test user:"
RESPONSE=$(curl -sk https://127.0.0.1/api/v1/auth/login \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Test@123!"}')
echo "$RESPONSE"
echo ""

# Extract token
TOKEN=$(echo "$RESPONSE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('access_token',''))" 2>/dev/null)

if [ -n "$TOKEN" ]; then
  echo "Got token!"
  echo ""
  echo "Get profile:"
  curl -sk https://127.0.0.1/api/v1/profile/me \
    -H "Authorization: Bearer $TOKEN"
  echo ""
fi
