# PROGRESS

Cloud resources first created: 2026-12-08T03:56Z (hard limit 2 hours, destroy no later than 05:56Z)

## Disk baseline (operation 4, 2026-12-08)

- Free on C: 51.99 GB. Docker disk file `docker_data.vhdx` 6.74 GB.
- Docker at baseline: 3 images (pgvector/pgvector:pg17, alpine/ollama:0.33.2, timescale/timescaledb), 3 containers (roblox-trend-analytics-postgres-1, casebook-embeddings, casebook-vector-db), 10 volumes, 6 networks (bridge, host, none, kind, casebook_default, roblox-trend-analytics_default). No kind clusters.
- Everything of this project runs under the compose project `ipg-local`, so cleanup matches only that name.

## Phase 0: scaffold
- [x] Layout, README, PROGRESS, DECISIONS, .gitignore, .gitattributes, .env.example, CI workflow

## Phase 1: local (SPECS §9)
- [ ] tests/: reports for every layer (unit, integration, headline replay)
- [ ] logs/: replay-100, kafka-consume, migrations, legacy-compare, predict, dead-letter
- [ ] screenshots/: 01-openapi onward
- [ ] CI green on main

Coverage matrix (SPECS §2)
- [ ] Python async microservices (AsyncIO)
- [ ] FastAPI in production style
- [ ] MySQL and PostgreSQL, schema and migrations
- [ ] Idempotency, webhooks, callbacks, retry policy
- [ ] Kafka and Redis
- [ ] pytest unit and integration tests
- [ ] Docker, CI/CD, Kubernetes
- [ ] Legacy PHP/Perl read and migrate to Python
- [ ] ML inference API, Terraform, AWS

## Phase 2: cloud (SPECS §10)
- [ ] screenshots/01-cloud-...png for the headline behaviour
- [ ] logs/ smoke output and resources.txt

## Phase 3: destroy (SPECS §11)
- [ ] destroy.sh run
- [ ] verify-destroyed.sh exits 0, output in proof/phase3-destroy/

## Phase 4: write-up
- [ ] docs/PORTFOLIO.md, README.md, proof/README.md
- [ ] Disk check passed (free space within 2 GB of baseline)
