#!/usr/bin/env bash
# Compare the PHP and Perl legacy code with the Python port, using a throwaway php+perl+python container.
# Runs the original ten-sample rule check, then the larger characterization run.
set -euo pipefail
cd "$(dirname "$0")/.."
MSYS_NO_PATHCONV=1 docker run --rm -v "$PWD:/w:ro" -w /w -e PYTHONDONTWRITEBYTECODE=1 \
  php:8.3-cli sh -c 'apt-get update -qq >/dev/null && apt-get install -y -qq python3 perl >/dev/null 2>&1 && python3 legacy/compare.py && echo && python3 legacy/characterize.py'
