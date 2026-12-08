#!/usr/bin/env bash
# Phase 3 check: nothing billable tagged for this project may remain. Exits 1 if something does.
set -uo pipefail
source "$(dirname "$0")/lib.sh"
cd "$ROOT"
OUT="${1:-proof/phase3-destroy/verify-destroyed.txt}"
mkdir -p "$(dirname "$OUT")"
fail=0
check() { # name, command output (empty = clean)
  local name="$1" out="$2"
  if [ -z "$out" ] || [ "$out" = "None" ]; then echo "OK    $name"; else echo "FOUND $name: $out"; fail=1; fi
}
{
  echo "verify-destroyed $(date -u +%Y-%m-%dT%H:%M:%SZ) region $AWS_REGION"
  check "EKS clusters" "$(aws eks list-clusters --query 'clusters[?starts_with(@,`ipg-`)]' --output text)"
  check "classic load balancers" "$(aws elb describe-load-balancers --query 'LoadBalancerDescriptions[].LoadBalancerName' --output text)"
  check "ALB/NLB load balancers" "$(aws elbv2 describe-load-balancers --query 'LoadBalancers[].LoadBalancerName' --output text)"
  check "EBS volumes (tagged)" "$(aws ec2 describe-volumes --filters Name=tag:Project,Values=inference-payments-gateway --query 'Volumes[].VolumeId' --output text)"
  check "EC2 instances (tagged, not terminated)" "$(aws ec2 describe-instances --filters Name=tag:Project,Values=inference-payments-gateway Name=instance-state-name,Values=pending,running,stopping,stopped --query 'Reservations[].Instances[].InstanceId' --output text)"
  check "NAT gateways" "$(aws ec2 describe-nat-gateways --filter Name=state,Values=pending,available --query 'NatGateways[].NatGatewayId' --output text)"
  check "VPCs (tagged)" "$(aws ec2 describe-vpcs --filters Name=tag:Project,Values=inference-payments-gateway --query 'Vpcs[].VpcId' --output text)"
  check "RDS instances" "$(aws rds describe-db-instances --query 'DBInstances[?starts_with(DBInstanceIdentifier,`ipg-`)].DBInstanceIdentifier' --output text)"
  check "ElastiCache clusters" "$(aws elasticache describe-cache-clusters --query 'CacheClusters[?starts_with(CacheClusterId,`ipg-`)].CacheClusterId' --output text)"
  check "ECR repositories" "$(aws ecr describe-repositories --query 'repositories[?starts_with(repositoryName,`ipg/`)].repositoryName' --output text)"
  check "S3 buckets" "$(aws s3api list-buckets --query 'Buckets[?starts_with(Name,`ipg-artifacts-`)].Name' --output text)"
  check "CloudWatch log groups" "$(aws logs describe-log-groups --log-group-name-prefix /aws/eks/ipg- --query 'logGroups[].logGroupName' --output text)"
  check "IAM roles" "$(aws iam list-roles --query 'Roles[?starts_with(RoleName,`ipg-`)].RoleName' --output text)"
  echo "-- tagging API (index can lag a few minutes; the direct checks above decide):"
  aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=inference-payments-gateway --query 'ResourceTagMappingList[].ResourceARN' --output text | tr '\t' '\n' | sed 's/^/   tagged: /'
  [ "$fail" = 0 ] && echo "RESULT: nothing billable remains" || echo "RESULT: resources remain"
} 2>&1 | tee "$OUT"
./scripts/redact.sh "$OUT"
exit $fail
