#!/usr/bin/env bash
# Phase 2: deploy the stack to AWS from this PC, run the smoke tests, capture logs.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
P2=proof/phase2-cloud
mkdir -p "$P2/logs" "$P2/tests" "$P2/screenshots" .local

aws sts get-caller-identity --query Arn --output text >/dev/null
date -u +%Y-%m-%dT%H:%M:%SZ > "$P2/logs/start-time.txt"

echo "== terraform apply"
tf init -input=false >/dev/null
tf apply -input=false -auto-approve | tee "$P2/logs/terraform-apply.txt" | tail -5

REGISTRY="$(tfout ecr_gateway | cut -d/ -f1)"
GW_IMG="$(tfout ecr_gateway):1.0.0"
INF_IMG="$(tfout ecr_inference):1.0.0"

echo "== build and push images"
docker compose build gateway inference
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY" >/dev/null
docker tag ipg-gateway:local "$GW_IMG"; docker tag ipg-inference:local "$INF_IMG"
docker push "$GW_IMG" >/dev/null; docker push "$INF_IMG" >/dev/null

echo "== kubeconfig, nodes"
aws eks update-kubeconfig --name "$(tfout cluster_name)" --kubeconfig "$KUBECONFIG" >/dev/null
for i in $(seq 1 60); do kubectl get nodes 2>/dev/null | grep -q ' Ready' && break; sleep 10; done
kubectl wait --for=condition=Ready node --all --timeout=300s

echo "== secret and helm release"
MY="$(tfout mysql_host)"; PG="$(tfout postgres_host)"; RD="$(tfout redis_host)"
MYPW="$(tfout mysql_password)"; PGPW="$(tfout postgres_password)"
kubectl create secret generic ipg-env \
  --from-literal=GATEWAY_MYSQL_URL="mysql+aiomysql://ledger:$MYPW@$MY:3306/ledger" \
  --from-literal=GATEWAY_MYSQL_SYNC_URL="mysql+pymysql://ledger:$MYPW@$MY:3306/ledger" \
  --from-literal=REDIS_URL="redis://$RD:6379/0" \
  --from-literal=INFERENCE_PG_URL="postgresql+asyncpg://registry:$PGPW@$PG:5432/registry?ssl=require" \
  --from-literal=INFERENCE_PG_SYNC_URL="postgresql+psycopg2://registry:$PGPW@$PG:5432/registry?sslmode=require" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
helm upgrade --install ipg deploy/helm --set gatewayImage="$GW_IMG" --set inferenceImage="$INF_IMG" --wait --timeout 10m

echo "== wait for the load balancer"
LB=""
for i in $(seq 1 60); do
  LB="$(kubectl get svc gateway -o jsonpath='{.status.loadBalancer.ingress[0].hostname}' 2>/dev/null || true)"
  [ -n "$LB" ] && curl -fsS -m 5 "http://$LB/healthz" >/dev/null 2>&1 && break
  sleep 10
done
echo "http://$LB" > .local/lb-url.txt
curl -fsS "http://$LB/healthz"; echo

echo "== smoke tests against http://$LB"
docker compose --profile test build tests
set +e
docker compose --profile test run --rm --no-deps -v "$PWD/$P2/tests:/out2" \
  -e BASE_URL="http://$LB" -e KAFKA_BOOTSTRAP= -e INFERENCE_URL= -e MERCHANT_CHECK_URL= -e PROOF_OUT=/out2 \
  tests pytest tests/integration -v --junitxml=/out2/pytest-cloud.xml | tee "$P2/tests/pytest-cloud.log"
TEST_RC=${PIPESTATUS[0]}
set -e

echo "== kafka event count inside the cluster"
KEY="$(sed -n 's/^idempotency key: //p' "$P2/tests/replay-100.txt")"
kubectl exec deploy/redpanda -- rpk topic consume payments.received -o start:end -f '%k\n' > .local/keys.txt || true
{ echo "topic payments.received on the Redpanda pod, key $KEY"; echo "events with this key: $(grep -cx "$KEY" .local/keys.txt || true)"; } | tee "$P2/logs/kafka-consume.txt"
mv -f "$P2/tests/replay-100.txt" "$P2/logs/replay-100.txt"
mv -f "$P2/tests/dead-letter.txt" "$P2/logs/dead-letter.txt" 2>/dev/null || true
mv -f "$P2/tests/predict.txt" "$P2/logs/predict.txt" 2>/dev/null || true

echo "== resources"
{
  echo "# Deployed AWS resources (account id redacted)"; echo
  echo "## Terraform state"; tf state list
  echo; echo "## EKS"; aws eks describe-cluster --name "$(tfout cluster_name)" --query 'cluster.{name:name,version:version,status:status}' --output table
  echo; echo "## RDS"; aws rds describe-db-instances --query 'DBInstances[?starts_with(DBInstanceIdentifier,`ipg-`)].{id:DBInstanceIdentifier,engine:Engine,version:EngineVersion,class:DBInstanceClass,status:DBInstanceStatus,public:PubliclyAccessible}' --output table
  echo; echo "## ElastiCache"; aws elasticache describe-cache-clusters --query 'CacheClusters[?starts_with(CacheClusterId,`ipg-`)].{id:CacheClusterId,engine:Engine,version:EngineVersion,node:CacheNodeType,status:CacheClusterStatus}' --output table
  echo; echo "## ECR"; aws ecr describe-repositories --query 'repositories[?starts_with(repositoryName,`ipg/`)].repositoryName' --output table
  echo; echo "## S3"; echo "$(tfout artifacts_bucket)"
} > "$P2/resources.txt"
{ kubectl get nodes -o wide; echo; kubectl get deploy,pods,svc -o wide; echo; kubectl logs deploy/gateway --tail=15; echo; kubectl logs deploy/inference --tail=8; echo; kubectl logs deploy/worker --tail=15; } > "$P2/logs/kubectl.txt"
aws s3 cp "$P2/logs/replay-100.txt" "s3://$(tfout artifacts_bucket)/replay-100.txt" >/dev/null
echo "uploaded replay-100.txt to the artifacts bucket" >> "$P2/logs/kubectl.txt"
./scripts/redact.sh "$P2"/resources.txt "$P2"/logs/*.txt "$P2"/tests/*.log "$P2"/tests/*.xml
date -u +%Y-%m-%dT%H:%M:%SZ > "$P2/logs/captured-time.txt"
echo "deploy finished, tests rc=$TEST_RC. Run scripts/capture-proof.sh phase2, then scripts/destroy.sh"
exit "$TEST_RC"
