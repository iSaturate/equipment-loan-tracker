#!/usr/bin/env bash
set -e
BASE_URL=${1:-http://localhost:80}

echo '=== 1. Health Check ==='
curl -i -s $BASE_URL/health
echo ''

echo '=== 2. Create Loan (201 Created) ==='
curl -i -s -X POST $BASE_URL/loans -H 'Content-Type: application/json' -d '{"equipmentName":"STM32F401 Nucleo","borrowerName":"Calvin","dueDate":"2026-12-20"}'
echo ''

echo '=== 3. Validation Error Test (400 Bad Request) ==='
curl -i -s -X POST $BASE_URL/loans -H 'Content-Type: application/json' -d '{"equipmentName":""}'
echo ''

echo '=== 4. List All Loans (200 OK) ==='
curl -i -s $BASE_URL/loans
echo ''
