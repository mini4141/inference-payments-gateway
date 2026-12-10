# Proof index

Each artifact on one line, with what it proves.

## Phase 1: local (Docker Compose, no cloud)

| Artifact | Proves |
|---|---|
| phase1-local/tests/pytest-unit.xml, .log | 17 unit tests: legacy rule, fee engine, settlement and signature ports, idempotency key rules, backoff |
| phase1-local/tests/pytest-integration.xml, .log | Compose integration: webhook to ledger to Kafka to callback, dead letter, predict |
| phase1-local/logs/replay-100.txt | Headline: the same webhook sent 100 times gives 1 ledger row and 1 event |
| phase1-local/logs/kafka-consume.txt | The single event read back from the Kafka topic |
| phase1-local/logs/dead-letter.txt | A failing callback ends in the dead-letter table after 3 attempts |
| phase1-local/logs/predict.txt | Prediction with model version, and the model row in the Postgres registry |
| phase1-local/logs/migrations.log | Alembic upgrades on MySQL and Postgres |
| phase1-local/logs/legacy-compare.txt | PHP, Perl and Python rule give identical output on 10 inputs; fee engine, settlement and signature port match on 873 more |
| phase1-local/screenshots/01-openapi.png, 02-inference-openapi.png | FastAPI OpenAPI pages |
| phase1-local/screenshots/03-ledger.png | Ledger read through the API |
| phase1-local/screenshots/04..11 | The logs above as screenshots (11 is the legacy characterization run) |

## Phase 2: cloud (AWS, ap-southeast-2)

| Artifact | Proves |
|---|---|
| phase2-cloud/resources.txt | EKS, RDS MySQL and Postgres, ElastiCache, ECR and S3 deployed from Terraform |
| phase2-cloud/tests/pytest-cloud.xml, .log | The integration tests run against the load balancer URL |
| phase2-cloud/logs/replay-100.txt | The 100-replay headline on the cloud deployment |
| phase2-cloud/logs/kafka-consume.txt | One event for the key on the Redpanda pod |
| phase2-cloud/logs/kubectl.txt | Nodes, pods, services and service logs |
| phase2-cloud/screenshots/ | The same as screenshots, plus the live OpenAPI page |

## Phase 3: destroy

| Artifact | Proves |
|---|---|
| phase3-destroy/verify-destroyed.txt | Nothing billable is left in the account |
