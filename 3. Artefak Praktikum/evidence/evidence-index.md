# Evidence Index

## Diagram (hasil render, disimpan bersama sumber `.puml`)

| Activity | Evidence | Purpose |
|---|---|---|
| 3.2 | `diagrams/01-workflow-architecture.png` | Workflow design |
| 3.3 | `diagrams/02-cap-analysis.png` | CAP decision |
| 3.3 | `diagrams/03-lambda-vs-kappa.png` | Architecture comparison |
| 3.4 | `diagrams/04-idempotency-design.png` | Idempotency design |

## Eksekusi

| Activity | Evidence | Purpose |
|---|---|---|
| 3.4 / 3.6 | `evidence/05-workflow-log.txt` | Log normal run, failure injection, recovery, dan duplicate-event test |

## Screenshot terminal (disarankan dilengkapi)

| Activity | Evidence | Purpose |
|---|---|---|
| 3.5 | screenshot `docker compose up` normal run | Service execution / workflow normal |
| 3.6 | screenshot `FAIL_MODE=1` | Failure reproduction / intentional failure |
| 3.6 | screenshot setelah `FAIL_MODE=0` | Recovery proof |
| 3.4 | screenshot `input-duplicate.csv` (4 baris → 3 records) | Duplicate-event / idempotency proof |

## Submission (3.9) — evidence final

Rendered PNG evidence (dari log eksekusi asli, lihat `logs/`):

| Evidence | Isi | Sumber log |
|---|---|---|
| `submission/evidence/E01-environment.png` | versi Docker + `docker compose config -q` | `logs/T0-environment.txt` |
| `submission/evidence/E02-successful-run.png` | run normal, `Validation passed` | `logs/T1-normal-run.txt` |
| `submission/evidence/E03-workflow.png` | diagram workflow (render `01-workflow-architecture.puml`) | `diagrams/` |
| `submission/evidence/E04-idempotency.png` | duplicate 4 rows → 3 records, rerun hash identik | `logs/T2`, `logs/T3`, `T3-hash-compare` |
| `submission/evidence/E05-failure.png` | `FAIL_MODE=1` → processor exit 1, validator tidak jalan | `logs/T4-failure.txt` |
| `submission/evidence/E06-recovery.png` | `FAIL_MODE=0` → `Validation passed` kembali | `logs/T5`, `logs/T6` |


## Diagram Rendering Evidence

For each required architecture/design diagram, retain:
- the `.puml` source;
- the rendered `.svg` or `.png`;
- the screenshot or evidence reference showing where the diagram was used.
