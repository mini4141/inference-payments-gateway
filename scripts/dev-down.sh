#!/usr/bin/env bash
# Stop the local stack and remove its containers, volumes and images.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose --profile test down -v --rmi local --remove-orphans
