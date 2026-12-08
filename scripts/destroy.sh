#!/usr/bin/env bash
# Phase 3: remove everything. Safe to re-run.
set -uo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
P3=proof/phase3-destroy
mkdir -p "$P3"
date -u +%Y-%m-%dT%H:%M:%SZ > "$P3/destroy-started.txt"

if tf state list 2>/dev/null | grep -q aws_eks_cluster; then
  CLUSTER="$(tfout cluster_name 2>/dev/null || true)"
  VPC="$(tfout vpc_id 2>/dev/null || true)"
  if [ -n "$CLUSTER" ]; then
    aws eks update-kubeconfig --name "$CLUSTER" --kubeconfig "$KUBECONFIG" >/dev/null 2>&1 || true
    echo "== scale workloads to 0 and remove the helm release (deletes the load balancer)"
    kubectl scale deploy --all --replicas=0 >/dev/null 2>&1 || true
    helm uninstall ipg --wait --timeout 5m 2>&1 || true
    for i in $(seq 1 30); do
      n="$(aws elb describe-load-balancers --query "length(LoadBalancerDescriptions[?VPCId=='$VPC'])" --output text 2>/dev/null || echo 0)"
      [ "$n" = "0" ] && break; sleep 10
    done
  fi
  BUCKET="$(tfout artifacts_bucket 2>/dev/null || true)"
  [ -n "$BUCKET" ] && aws s3 rm "s3://$BUCKET" --recursive >/dev/null 2>&1 || true
fi

echo "== terraform destroy (ECR repos use force_delete, the bucket force_destroy)"
tf init -input=false >/dev/null 2>&1 || true
tf destroy -input=false -auto-approve || { echo "retry after 60s"; sleep 60; tf destroy -input=false -auto-approve; }
rc=$?
docker logout "$(aws sts get-caller-identity --query Account --output text 2>/dev/null).dkr.ecr.$AWS_REGION.amazonaws.com" >/dev/null 2>&1 || true
date -u +%Y-%m-%dT%H:%M:%SZ > "$P3/destroy-finished.txt"
exit $rc
