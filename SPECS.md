# SPECS.md: Inference Payments Gateway

## 1. Summary

Merchants and payment providers use the gateway. Providers post webhooks, merchants request predictions (for example a risk score) and read the ledger. Everything is async Python on FastAPI, with MySQL for the ledger, Postgres for the model registry, Kafka for events and Redis for idempotency keys.

**Demo story:**
1. Start the stack and seed merchants.
2. POST one payment webhook, then replay it 100 times: one ledger row, one Kafka event.
3. Call `/v1/predict` and see the score, served from the inference service.
4. Force a failing callback target and watch retries and the dead-letter row.
5. Run the ported legacy rule and compare its output with the original PHP/Perl output.

## 2. Requirement coverage matrix

Each row is a requirement found in the mapped jobs, in generic words (no company names). `Covered by` points to code or config. `Proof` points to a file in `proof/`.

| Requirement | Covered by | Proof |
|---|---|---|
| Python 5+ years style async microservices (AsyncIO) | `services/gateway`, `services/inference` | `phase1-local/tests/pytest.xml` |
| FastAPI in production style | all HTTP services | `screenshots/01-openapi.png` |
| MySQL and PostgreSQL, schema and migrations | Alembic migrations per DB | `logs/migrations.log` |
| Idempotency, webhooks, callbacks, retry policy | `gateway/webhooks`, `gateway/callbacks` | `logs/replay-100.txt` |
| Kafka and Redis | outbox publisher, idempotency cache | `logs/kafka-consume.txt` |
| pytest unit and integration tests | `tests/` | `tests/pytest.xml` |
| Docker, CI/CD, Kubernetes | Dockerfiles, Helm chart, Actions | `phase2-cloud/logs/kubectl.txt` |
| Legacy PHP/Perl read and migrate to Python | `legacy/`, `gateway/rules.py` | `logs/legacy-compare.txt` |
| ML inference API, Terraform, GCP | `services/inference`, `infra/` | `phase2-cloud/resources.txt` |

Mapped jobs (internal, kept out of the repo): 4, 5, 2, 27. Headline items: FastAPI + AsyncIO, MySQL/Postgres, Kafka/Redis, Terraform on GCP, ML inference endpoint.

## 3. Architecture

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

## 4. Repository layout

```
services/gateway/      FastAPI app, outbox, callbacks
services/inference/    model training + serving
legacy/                sample PHP and Perl scripts
migrations/            Alembic (mysql, postgres)
infra/                 Terraform (GKE, Cloud SQL, Memorystore, registry)
deploy/helm/           Helm chart
scripts/  docs/  tests/  proof/
```

## 5. Features (end-to-end)

### F1: Idempotent webhooks
- `POST /v1/webhooks/payments` with an `Idempotency-Key` header, stored in Redis then the MySQL ledger.
- Writes an outbox row and publishes one Kafka event.
- **Accept:** 100 replays give 1 ledger row and 1 event.

### F2: Callback worker with retries
- Consumes Kafka, calls the merchant URL, backoff retries, dead-letter table.
- **Accept:** A failing target ends in the dead-letter table after N tries.

### F3: Inference service
- `POST /v1/predict` returns a score from a scikit-learn model; model metadata in Postgres.
- **Accept:** A prediction call returns a score and logs the model version.

### F4: Legacy port
- `legacy/rule.php` and `legacy/rule.pl` replaced by `rules.py`; a compare script runs all three.
- **Accept:** Outputs of the three implementations match on sample inputs.

## 6. Data model

- `ledger(id, idem_key, merchant_id, amount, status, created_at)` in MySQL
- `outbox(id, topic, payload, sent_at)` in MySQL
- `dead_letter(id, event_id, attempts, last_error)` in MySQL
- `models(id, name, version, metrics_json)` in Postgres

## 7. Interfaces

- **HTTP:** `POST /v1/webhooks/payments`, `GET /v1/ledger`, `POST /v1/predict`, `GET /healthz`.
- **Kafka:** topic `payments.received`.

## 8. Test plan

| Layer | Test |
|---|---|
| unit | rules port and idempotency key logic |
| integration | compose: webhook to ledger to Kafka to callback |
| headline | replay 100 times, assert 1 row and 1 event |
| smoke (cloud) | webhook then predict against the cloud URL |

## 9. Phase 1: Local

Docker Compose runs the gateway, inference, MySQL, Postgres, Redis and Redpanda. No cloud calls.

- [ ] `tests/`: test reports for every layer in §8
- [ ] `logs/`: output of the headline check and each requirement log named in §2
- [ ] `screenshots/01-...png` onward: one per screenshot named in §2, named NN-what-it-shows

## 10. Phase 2: Cloud (GCP)

| Local | GCP |
|---|---|
| Compose services | GKE Autopilot (Helm) or Cloud Run |
| MySQL / Postgres containers | Cloud SQL MySQL and Postgres |
| Redis | Memorystore |
| Redpanda | Pub/Sub or Managed Kafka (kept behind the same producer interface; log the choice) |
| local images | Artifact Registry |

`scripts/deploy.sh`:
1. `terraform apply` in `infra/`
2. build and push images
3. run migrations and seed
4. run the replay test and one predict call against the cloud URL

- [ ] `screenshots/01-cloud-....png` for the headline behaviour on the cloud
- [ ] `logs/` smoke output, `resources.txt`

## 11. Phase 3: Destroy

Run `scripts/destroy.sh` (scale workloads to 0 and empty Artifact Registry, then `terraform destroy`). `verify-destroyed.sh` checks for no Cloud SQL instances, GKE clusters, Memorystore, Cloud Run services and Artifact Registry repos.

## 12. Out of scope

Real payment providers, authentication, multi-tenant admin, model quality.
