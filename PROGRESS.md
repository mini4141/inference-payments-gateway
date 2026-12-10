# PROGRESS

Cloud resources first created: 2026-12-08T03:56Z (hard limit 2 hours, destroy no later than 05:56Z)

## Disk baseline (operation 4, 2026-12-08)

- Free on C: 51.99 GB. Docker disk file `docker_data.vhdx` 6.74 GB.
- Docker at baseline: 3 images (pgvector/pgvector:pg17, alpine/ollama:0.33.2, timescale/timescaledb), 3 containers (roblox-trend-analytics-postgres-1, casebook-embeddings, casebook-vector-db), 10 volumes, 6 networks (bridge, host, none, kind, casebook_default, roblox-trend-analytics_default). No kind clusters.
- Everything of this project runs under the compose project `ipg-local`, so cleanup matches only that name.

## Phase 0: scaffold
- [x] Layout, README, PROGRESS, DECISIONS, .gitignore, .gitattributes, .env.example, CI workflow

## Phase 1: local (SPECS §9)
- [x] tests/: reports for every layer (unit, integration, headline replay)
- [x] logs/: replay-100, kafka-consume, migrations, legacy-compare, predict, dead-letter
- [x] screenshots/: 01-openapi onward
- [ ] CI green on main

Coverage matrix (SPECS §2)
- [x] Python async microservices (AsyncIO)
- [x] FastAPI in production style
- [x] MySQL and PostgreSQL, schema and migrations
- [x] Idempotency, webhooks, callbacks, retry policy
- [x] Kafka and Redis
- [x] pytest unit and integration tests
- [x] Docker, CI/CD, Kubernetes
- [x] Legacy PHP/Perl read and migrate to Python
- [x] ML inference API, Terraform, AWS

## Phase 2: cloud (SPECS §10)
- [x] screenshots/01-cloud-...png for the headline behaviour
- [x] logs/ smoke output and resources.txt

## Phase 3: destroy (SPECS §11)
- [x] destroy.sh run
- [x] verify-destroyed.sh exits 0, output in proof/phase3-destroy/

## Phase 4: write-up
- [x] docs/PORTFOLIO.md, README.md, proof/README.md
- [ ] Disk check passed (free space within 2 GB of baseline)

## Notes
- Phase 2 window: 2026-12-08 03:56Z to destroy complete 04:27Z (under 1 hour). Smoke tests 5 passed on the load balancer URL.
- Phase 3: `destroy.sh` removed 30 resources, `verify-destroyed.sh` exit 0.

## Follow-up 2026-12-10: legacy round two
- [x] `legacy/fees.php`, `settle.pl`, `sig.php` and Python ports `gateway/fees.py`, `signature.py`
- [x] 8 new unit tests (17 unit total); `legacy/characterize.py` 873 cases, ALL MATCH; proof logs and screenshot 11 updated
- Integration tests and the cloud run were not repeated: no gateway behaviour changed.
