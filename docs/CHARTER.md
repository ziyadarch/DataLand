# DataLand charter

## Goal
Build a deliberately over-engineered data platform for a fictional theme park, then measure which parts are actually necessary.
Headline question for every tool: *why does it exist, and what happens if we remove it?*

## Scope rule
A tool is in only if it has (1) a named job and (2) a visible output. Each tool gets a card in `docs/tool-cards/`.

## Machine limits
Windows + WSL2, 16 GB RAM (WSL2 capped at 11 GB), 12 threads, 2 GB GPU (CPU-only ML).
Rule: one phase stack at a time. Measured RAM goes on each tool card.

## Hats (solo)
Data engineer, analytics engineer, ML engineer, platform/DevOps, governance.

## Decisions
| Decision | Choice |
|---|---|
| Repo | Monorepo, folder per layer |
| Runtime | Docker Compose profiles per phase; Kubernetes (kind) + ArgoCD in a later, isolated phase |
| CI/CD | GitLab CI first; ArgoCD and GitLab push-CD compared later |
| Data | Simulated core (seeded, deterministic) + real external drivers (weather, holidays) |
| Contracts | `contracts/sources.yaml` is the source of truth; tests enforce it |
| Table format | Iceberg on MinIO (Phase 1) |
| Orchestrator | Airflow first, Dagster later as the redundant one |

## Definition of done (per phase)
1. Starts and stops with one command
2. Re-run safe (idempotent)
3. At least one automated check
4. One visible output (dashboard, table, API response)
5. README + tool cards updated, "remove it" experiment written up

## Phases
0 Foundation, 1 Batch lakehouse, 2 Analytics engineering, 3 Streaming, 4 More databases, 5 ML, 6 AI/RAG, 7 Platform (CI/CD, K8s, ArgoCD), 8 Governance and observability.
