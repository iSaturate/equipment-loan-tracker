#!/usr/bin/env bash
BASE_URL=${1:-http://localhost:80}
J='Content-Type: application/json'
UUID='[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
echo '=== 1. Health (200) ==='; curl -i -s $BASE_URL/health; echo
echo '=== 2. Create (201) ==='
RES=$(curl -i -s -X POST $BASE_URL/loans -H "$J" -d '{"equipmentName":"STM32F401 Nucleo","borrowerName":"Calvin","dueDate":"2026-12-20"}'); echo "$RES"
ID=$(echo "$RES" | grep -oE "$UUID" | head -1)
echo "loanId=$ID"
echo '=== 3. Validation error (400) ==='; curl -i -s -X POST $BASE_URL/loans -H "$J" -d '{"equipmentName":""}'; echo
echo '=== 4. List (200) ==='; curl -i -s $BASE_URL/loans; echo
echo '=== 5. Get by id (200) ==='; curl -i -s $BASE_URL/loans/$ID; echo
echo '=== 6. Update to returned (200) ==='; curl -i -s -X PUT $BASE_URL/loans/$ID -H "$J" -d '{"status":"returned"}'; echo
echo '=== 7. Invalid status (400) ==='; curl -i -s -X PUT $BASE_URL/loans/$ID -H "$J" -d '{"status":"lost"}'; echo
echo '=== 8. Delete (200) ==='; curl -i -s -X DELETE $BASE_URL/loans/$ID; echo
echo '=== 9. Get deleted (404) ==='; curl -i -s $BASE_URL/loans/$ID; echo
