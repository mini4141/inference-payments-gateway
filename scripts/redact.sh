#!/usr/bin/env bash
# Redact account ids, access keys and the deployer's public IP from the files given.
set -euo pipefail
MYIP="$(curl -fsS https://checkip.amazonaws.com 2>/dev/null | tr -d '[:space:]' || true)"
for f in "$@"; do
  sed -E -i 's/\b[0-9]{12}\b/<ACCOUNT_ID>/g; s/\b(AKIA|ASIA)[A-Z0-9]{16}\b/<ACCESS_KEY>/g' "$f"
  if [ -n "$MYIP" ]; then sed -i "s/$MYIP/<DEPLOYER_IP>/g" "$f"; fi
done
