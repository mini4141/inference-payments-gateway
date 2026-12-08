#!/usr/bin/env bash
# Load a few demo payments through the real webhook endpoint (idempotent: fixed keys).
set -euo pipefail
BASE_URL="${BASE_URL:-http://localhost:18000}"
for i in 1 2 3; do
  curl -fsS -X POST "$BASE_URL/v1/webhooks/payments" \
    -H "Idempotency-Key: seed-payment-000$i" -H 'Content-Type: application/json' \
    -d "{\"merchant_id\":\"merchant-$i\",\"amount\":$((i * 12500)),\"currency\":\"USD\"}" >/dev/null
done
echo "seeded 3 payments"
