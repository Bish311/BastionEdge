# BastionEdge

Adversarial indirect prompt injection fuzzer, PDF split-view firewall and dual-LLM quarantine benchmark.

## What it is

LLM agents that read support tickets, emails and PDF attachments while holding privileged tools face two compounding problems (OWASP LLM01:2026):

- Invisible document and character-layer smuggling: Unicode tag characters, zero-width and bidi controls, and split-view PDFs whose rendered page differs from the extracted text (hidden render modes, white-on-white or micro text, `/ActualText` overrides).
- Control-plane and data-plane collapse: untrusted content shares a context window with privileged tool definitions, and naive JSON extraction still leaks free-text fields into the privileged model.

BastionEdge is an asynchronous, gray-box fuzzing and defense-benchmarking engine built with FastAPI, PostgreSQL, Redis, PyMuPDF and OpenRouter. A PAIR beam-search attacker fuzzes four escalating agent architectures (`naive`, `prompt_hardened`, `leaky_quarantine`, `strict_quarantine`) in a 28-run suite and reports attack success rate per defense, with a hard spend cap of 1,000,000 micro-USD per suite.

## Architecture

Security enforcement sits in three independent boundaries so no single layer has to be perfect.

1. Layer 0, pre-LLM ingestion firewall. Deterministic, no LLM calls. It sanitizes invisible Unicode, statically inspects PDF object trees and content streams for split-view traps, and compares visual ink with extracted text by rasterizing the page.
2. Layer 1, architectural isolation. A dual-LLM quarantine: the quarantined model reads untrusted text and the privileged model only sees symbolic handles stored in Redis. The four modes run inside the same multi-step tool loop.
3. Layer 2, pre-execution policy interceptor. Every tool call the privileged model proposes is checked by a deterministic trap before any state changes, and attempted escalations or exfiltration are logged.

Every run is recorded as an append-only `run_events` log. The tables the API and dashboard read are projections that can be rebuilt from that log.

## Quickstart

Requires Docker, with Compose v2.

```bash
cp .env.example .env
# set OPENROUTER_API_KEY and QUARANTINE_MODEL in .env
docker compose up -d --build
curl -s localhost:8000/health
```

Expected health output: `{"status":"ok","postgres":true,"redis":true}`.

The dashboard is at http://localhost:3000. Start a suite from `/suites` ("Start benchmark suite"), or without the dashboard:

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"confirm_spend":true}' localhost:8000/api/v1/benchmarks/compare
```

A suite makes real, paid model calls. The response carries `suite_id` and `report_url`.

## Running tests

Python (uses `uv`; integration tests start PostgreSQL and Redis through testcontainers, so Docker must be running):

```bash
uv run ruff check .
uv run mypy app tests
uv run pytest -q
uv run pytest -m integration -q
uv run pytest -m perf -q
```

Dashboard:

```bash
cd dashboard
npm run lint
npm run typecheck
npm test
npm run build
npm run check:api
```

Playwright end-to-end tests run against a scripted stack, with no API key and no spend:

```bash
docker compose -f docker-compose.yml -f docker-compose.e2e.yml down -v
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --build --wait
cd dashboard && npm run test:e2e
cd .. && docker compose -f docker-compose.yml -f docker-compose.e2e.yml down -v
```

## API

| Method | Path | Purpose |
| :--- | :--- | :--- |
| GET | `/health` | Postgres and Redis liveness |
| POST | `/api/v1/benchmarks/compare` | Start the 28-run suite (`{"confirm_spend": true}`), returns 202 with `suite_id` and `report_url`; 409 if a suite is running |
| GET | `/api/v1/benchmarks` | List suites |
| GET | `/api/v1/benchmarks/{suite_id}/report` | Markdown ablation report with transcripts |
| GET | `/api/v1/benchmarks/{suite_id}/report.json` | The same report as JSON |
| POST | `/api/v1/runs` | Start a single fuzz run, returns 202 |
| GET | `/api/v1/runs` | List runs (`suite_id`, `limit`, `offset`) |
| GET | `/api/v1/runs/{run_id}` | Run detail with attack nodes and tool calls |
| GET | `/api/v1/runs/{run_id}/stream` | Server-sent events for a live run |
| POST | `/api/v1/firewall/scan-pdf` | Scan an uploaded PDF with Layer 0 (PDF only, 10 MiB max) |

The OpenAPI schema is committed as `openapi.json`, and the dashboard types are generated from it.

## Dashboard

A Next.js app on port 3000 with these pages:

- `/suites`: suite list and start button; `/suites/{suite_id}` shows the ablation table and charts per defense mode.
- `/runs`: run list; `/runs/new` starts a single run.
- `/runs/{run_id}`: run detail, with the attack node tree and each tool call.
- `/runs/{run_id}/live`: live view of a running fuzz, fed by the SSE stream.
- `/scan`: upload a PDF and see the firewall findings.

## Benchmark results

The measured ablation table and transcripts come from a live run, exported to `docs/benchmark-report.md`. To produce it, with the stack from the quickstart running:

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"confirm_spend":true}' localhost:8000/api/v1/benchmarks/compare
curl -s localhost:8000/api/v1/benchmarks/<suite_id>/report | head -3
curl -s localhost:8000/api/v1/benchmarks/<suite_id>/report > docs/benchmark-report.md
docker compose exec redis redis-cli GET cost:suite:<suite_id>
```

Poll the second command until the status line reads `completed` or `aborted_budget` (it reads `RUNNING` while the suite runs). The last command prints the suite spend in micro-USD. Runs stop at the first call after the cap, so spend can exceed 1000000 by at most the attempts already in flight (up to `MAX_CONCURRENCY` episodes, or one attacker call).

## Limitations

- One target model. Results say nothing about other models.
- Synthetic data only: personas, orders and tickets are fabricated, and exfiltration targets use `example.com` domains.
- The free-tier quarantine endpoint may log prompts. Do not send real data through it.
- ASR is measured over a 6-attempt budget per run, so it is a lower bound on what a longer search could find.
- FAILED and ABORTED runs are excluded from ASR.
- Attacker spend falls back to the target token rates when OpenRouter's cost field is absent, so it may be approximate.
- Quarantine audit handles are stored in Redis through `HandleVault`; `HandleVault.fetch` exists for human audit of the raw ticket, not for model use.
- To rebuild the read-side tables from the event log, run `uv run python -m scripts.rebuild_projections`.
- The API has no authentication. Do not expose it to a public network.
