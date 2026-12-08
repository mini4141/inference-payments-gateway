# Decisions

One line each: date, decision, reason.

- 2026-12-08 Python 3.12 is not installed on the host (3.14 is). All Python runs in containers (`python:3.12-slim`), so nothing is installed on the PC and the disk rule is easy to keep.
- 2026-12-08 Tooling found on the host: Terraform 1.17.2, kubectl 1.36.1, Helm 4.3.2, Docker 29.10.1, AWS CLI v2, gh. Nothing installed with winget.
- 2026-12-08 Kafka is Redpanda v24.2.7 locally and as a single pod on EKS (no MSK: cost and create time).
- 2026-12-08 PyTorch is skipped (optional in the stack list); scikit-learn serves the model. Reason: image size and push time.
- 2026-12-08 One gateway image, three commands (API, worker, mock merchant). Reason: fewer images to build and push.
- 2026-12-08 The outbox relay and the callback consumer run in one worker process. Reason: one deployment, same retry code path.
- 2026-12-08 Each service runs its own Alembic migration at start (`alembic upgrade head && exec uvicorn`), one replica each. Reason: no separate migration job, same flow locally and on EKS.
- 2026-12-08 The toy dataset is generated with a fixed seed at image build time. Reason: no data files, fully reproducible.
- 2026-12-08 Integration tests run in a test container on the compose network (profile `test`). Reason: no Python on the host.
- 2026-12-08 Screenshots are rendered by Playwright (official Playwright image, removed after). Terminal-style pages are rendered from the captured logs; `/docs` is shot live.
