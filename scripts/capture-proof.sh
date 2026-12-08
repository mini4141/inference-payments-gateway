#!/usr/bin/env bash
# Capture screenshots for a phase with headless Chromium. Usage: capture-proof.sh phase1|phase2
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
PHASE="${1:?usage: capture-proof.sh phase1|phase2}"
IMAGE=mcr.microsoft.com/playwright/python:v1.49.1-noble
run_shots() { # args: network-or-"" then shot specs, outdir in $OUT
  local net="$1"; shift
  docker run --rm ${net:+--network "$net"} -v "$PWD:/w" -w /w "$IMAGE"     sh -c 'pip install -q playwright==1.49.1 >/dev/null 2>&1 && python scripts/render_shots.py "$@"' sh "$OUT" "$@"
}
case "$PHASE" in
  phase1)
    OUT=proof/phase1-local/screenshots; L=proof/phase1-local/logs; T=proof/phase1-local/tests
    # a few live calls so the ledger page has data
    curl -fsS "http://localhost:18000/v1/ledger?limit=5" > "$L/ledger.json"
    run_shots ipg-local_default \
      "url:http://gateway:8000/docs:01-openapi.png" \
      "url:http://inference:8001/docs:02-inference-openapi.png" \
      "url:http://gateway:8000/v1/ledger?limit=5:03-ledger.png" \
      "text:Replay the same webhook 100 times:$L/replay-100.txt:04-replay-100.png" \
      "text:Kafka consume for the replayed key:$L/kafka-consume.txt:05-kafka-consume.png" \
      "text:Prediction and model registry (Postgres):$L/predict.txt:06-predict.png" \
      "text:Failing callback ends in the dead-letter table:$L/dead-letter.txt:07-dead-letter.png" \
      "text:PHP, Perl and Python rule compared:$L/legacy-compare.txt:08-legacy-compare.png" \
      "text:Alembic migrations and model registration:$L/migrations.log:09-migrations.png" \
      "text:pytest integration run:$T/pytest-integration.log:10-pytest.png"
    ;;
  phase2)
    OUT=proof/phase2-cloud/screenshots; L=proof/phase2-cloud/logs; P=proof/phase2-cloud
    LB="$(cat .local/lb-url.txt)"
    run_shots "" \
      "url:$LB/docs:01-cloud-openapi.png" \
      "text:Replay 100 times on the cloud deployment:$L/replay-100.txt:02-cloud-replay-100.png" \
      "text:Kafka event count on the Redpanda pod:$L/kafka-consume.txt:03-cloud-kafka-consume.png" \
      "text:Deployed AWS resources:$P/resources.txt:04-cloud-resources.png" \
      "text:kubectl nodes, pods, services and logs:$L/kubectl.txt:05-cloud-kubectl.png" \
      "text:Cloud smoke tests:$P/tests/pytest-cloud.log:06-cloud-pytest.png"
    ;;
esac
