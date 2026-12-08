#!/usr/bin/env bash
# Shared settings for the cloud scripts. Source this file.
export MSYS_NO_PATHCONV=1
export AWS_PROFILE="inference-payments-gateway-deployer"
export AWS_REGION="ap-southeast-2"
export AWS_DEFAULT_REGION="$AWS_REGION"
export AWS_PAGER=""
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
winpath() { cygpath -m "$1" 2>/dev/null || echo "$1"; }  # native Windows tools need C:/ paths
export KUBECONFIG="$(winpath "$ROOT")/.local/kubeconfig"
export TF_IN_AUTOMATION=1
tf() { terraform -chdir="$(winpath "$ROOT")/infra" "$@"; }
tfout() { tf output -raw "$1"; }
