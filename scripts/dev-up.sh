#!/usr/bin/env bash
# Build and start the local stack, then seed demo data.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose up -d --build --wait
./scripts/seed.sh
echo "gateway: http://localhost:18000/docs   inference: http://localhost:18001/docs"
