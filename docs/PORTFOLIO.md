# Inference Payments Gateway

An async Python gateway that accepts payment webhooks and serves ML predictions. The one behaviour I wanted to prove: the same webhook replayed 100 times produces exactly one ledger row and one Kafka event.

## Problem

Payment providers retry webhooks, and merchants call a risk-score endpoint on the same platform. Both paths have to be idempotent and retry-safe, and an old PHP/Perl fee rule still has to give the same answers after it moves to Python.

## Architecture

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

How the headline works: a Redis `SET NX` on the `Idempotency-Key` answers most duplicates cheaply. A unique key on the MySQL ledger is the safety net when Redis is cold or two requests race. The ledger row and the outbox row are written in one transaction. The worker relays the outbox to Kafka and marks the row sent only after the broker acknowledges it. The callback consumer retries a merchant URL with exponential backoff and writes a dead-letter row after the last attempt.

## Stack to requirement

| Requirement | Where | Proof |
|---|---|---|
| Python AsyncIO microservices | `services/gateway`, `services/inference`, `gateway/worker.py` | [pytest-integration.log](../proof/phase1-local/tests/pytest-integration.log) |
| FastAPI | all HTTP services | [01-openapi.png](../proof/phase1-local/screenshots/01-openapi.png) |
| MySQL and PostgreSQL, Alembic | `migrations/mysql`, `migrations/postgres` | [migrations.log](../proof/phase1-local/logs/migrations.log) |
| Idempotency, webhooks, callbacks, retries | `gateway/main.py`, `gateway/worker.py` | [replay-100.txt](../proof/phase1-local/logs/replay-100.txt), [dead-letter.txt](../proof/phase1-local/logs/dead-letter.txt) |
| Kafka and Redis | outbox relay, idempotency cache | [kafka-consume.txt](../proof/phase1-local/logs/kafka-consume.txt) |
| pytest unit and integration | `tests/` | [pytest-unit.log](../proof/phase1-local/tests/pytest-unit.log) |
| Docker, CI/CD, Kubernetes, Helm | Dockerfiles, `deploy/helm`, GitHub Actions | [kubectl.txt](../proof/phase2-cloud/logs/kubectl.txt) |
| PHP and Perl legacy read and ported (a fee engine, a settlement batch and a webhook signature check, plus the first rule) | `legacy/`, `gateway/rules.py`, `gateway/fees.py`, `gateway/signature.py` | [legacy-compare.txt](../proof/phase1-local/logs/legacy-compare.txt) |
| ML inference API | `services/inference` (scikit-learn) | [predict.txt](../proof/phase1-local/logs/predict.txt) |
| Terraform on AWS | `infra/` | [resources.txt](../proof/phase2-cloud/resources.txt) |

## Key screenshots

![OpenAPI](../proof/phase1-local/screenshots/01-openapi.png)
![Replay 100 times locally](../proof/phase1-local/screenshots/04-replay-100.png)
![Legacy comparison](../proof/phase1-local/screenshots/08-legacy-compare.png)
![Legacy characterization run](../proof/phase1-local/screenshots/11-legacy-characterize.png)
![Replay 100 times on AWS](../proof/phase2-cloud/screenshots/02-cloud-replay-100.png)
![Kafka event count on the Redpanda pod](../proof/phase2-cloud/screenshots/03-cloud-kafka-consume.png)
![Deployed AWS resources](../proof/phase2-cloud/screenshots/04-cloud-resources.png)

## What was hard

- **Exactly one event.** Writing to Kafka inside the request would give two events if the process died between the ledger write and the publish. The outbox moves that risk to a relay that only marks a row sent after the broker acknowledges it.
- **Starting order.** The worker, the broker and the databases come up at different times, both locally and on EKS. Each loop in the worker restarts itself after a failure, so no start-up ordering is needed.
- **EKS without NAT.** Nodes sit in public subnets and the databases in subnets with no route out, so there is no NAT gateway to pay for and the databases are not reachable from the internet.
- **Legacy migration.** The old code uses floats and loose input handling, and the same fee rule lives in both PHP and Perl. The port uses exact integer arithmetic, and a characterization run feeds the same 873 inputs (827 fee cases, 30 settlement batches, 16 signature cases) to the old code and the new code. All matched; the new modules are tested libraries and are not wired into the webhook endpoint. See [MIGRATION.md](MIGRATION.md).
- **A clean destroy.** The load balancer created by the Kubernetes service is removed first (`helm uninstall`), then Terraform destroys the rest. ECR and S3 are force-destroyable. `verify-destroyed.sh` checks the account directly instead of trusting the tag index, which lagged by one stale entry in the final run.

## Cost

About USD 0.50 for the showcase. The stack was alive for about 30 minutes (03:56 to 04:27 UTC, including destroy): one EKS control plane, one t3.medium node, two db.t4g.micro databases, one cache.t4g.micro node and one classic load balancer. No NAT gateway.

## Reproduce

```bash
./scripts/dev-up.sh && ./scripts/test-all.sh      # local, Docker only
./scripts/deploy.sh                               # AWS, needs the deployer profile
./scripts/capture-proof.sh phase2
./scripts/destroy.sh && ./scripts/verify-destroyed.sh
```

Decisions that deviated from the plain spec are in [DECISIONS.md](DECISIONS.md).
