#!/usr/bin/env bash
# Run every local test layer in containers: unit, integration (compose), headline replay, legacy compare.
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."
OUT=proof/phase1-local
mkdir -p "$OUT/tests" "$OUT/logs"
docker compose up -d --build --wait
docker compose --profile test build tests
docker compose --profile test run --rm tests pytest tests/unit -v --junitxml=/out/pytest-unit.xml | tee "$OUT/tests/pytest-unit.log"
docker compose --profile test run --rm tests pytest tests/integration -v --junitxml=/out/pytest-integration.xml | tee "$OUT/tests/pytest-integration.log"
# replay/kafka/dead-letter/predict evidence is written by the integration tests into /out
for f in replay-100 kafka-consume dead-letter predict; do mv -f "$OUT/tests/$f.txt" "$OUT/logs/$f.txt"; done
./scripts/legacy-compare.sh | tee "$OUT/logs/legacy-compare.txt"
docker compose logs --no-color gateway inference | grep -E "alembic|Running upgrade|Context impl|model registered" > "$OUT/logs/migrations.log" || true
echo "ALL LOCAL TESTS PASSED"
