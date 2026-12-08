# AI usage

Claude Code wrote the first version of the services, tests, Terraform and Helm chart from `SPECS.md`. Every change was reviewed by reading the diff, then run: unit tests, the compose integration tests (including the 100-replay check), `terraform validate`, `helm lint` and a real deploy to AWS followed by a destroy check. Output that did not pass those checks was fixed or dropped. Decisions that deviated from the plan are in `docs/DECISIONS.md`.
