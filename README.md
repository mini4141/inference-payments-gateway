# Inference Payments Gateway

[![ci](https://github.com/mini4141/inference-payments-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/mini4141/inference-payments-gateway/actions/workflows/ci.yml)

Async Python gateway that takes payment webhooks and serves ML inference. Replaying the same webhook 100 times creates exactly one ledger row and one Kafka event.

- Gateway: FastAPI, AsyncIO, Redis idempotency keys, MySQL ledger with an outbox, Kafka (Redpanda) events
- Callback worker: retries with exponential backoff, dead-letter table
- Inference service: scikit-learn model, registry in PostgreSQL
- Legacy PHP and Perl code ported to Python: a fee rule, a fee engine, a settlement batch and a webhook signature check, checked with a characterization run (`docs/MIGRATION.md`)
- Terraform for EKS, RDS (MySQL and Postgres), ElastiCache Redis, ECR and S3; Helm chart for the workloads

```mermaid
flowchart LR
  P[Payment provider] -->|webhook| G[FastAPI gateway]
  M[Merchant] -->|predict, ledger| G
  G --> R[(Redis idempotency)]
  G --> L[(MySQL ledger)]
  G -->|outbox| K[[Kafka]]
  G -->|HTTP| I[Inference service]
  I --> PG[(Postgres registry)]
  K --> W[Callback worker]
  W -->|retry, DLQ| M
```

## Quickstart (needs Docker only)

```bash
./scripts/dev-up.sh        # build, start, seed. API docs at http://localhost:18000/docs
./scripts/test-all.sh      # unit, integration, 100x replay, legacy comparison
./scripts/dev-down.sh      # stop and remove containers, volumes, images
```

## Cloud (AWS, from this PC)

```bash
./scripts/deploy.sh            # terraform apply, push images, helm install, smoke tests
./scripts/capture-proof.sh phase2
./scripts/destroy.sh && ./scripts/verify-destroyed.sh
```

Needs the AWS profile `inference-payments-gateway-deployer`. The stack is up for about an hour per showcase and is destroyed right after.

## More

- Proof of every claim: [proof/README.md](proof/README.md)
- Write-up: [docs/PORTFOLIO.md](docs/PORTFOLIO.md)
- Decisions: [docs/DECISIONS.md](docs/DECISIONS.md), AI usage: [docs/AI_USAGE.md](docs/AI_USAGE.md)
