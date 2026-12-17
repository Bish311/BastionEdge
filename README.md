# BastionEdge
[![CI](https://github.com/Bish311/BastionEdge/actions/workflows/ci.yml/badge.svg)](https://github.com/Bish311/BastionEdge/actions/workflows/ci.yml)

A fuzzer and benchmark for indirect prompt injection against tool-using LLM agents. It covers stealth PDFs, Unicode smuggling, and the dual-LLM quarantine pattern.

BastionEdge attacks a customer-support agent that has real tools: order lookup, refunds, email and escalation to a human. The attack arrives only through the ticket the agent reads, and an automated PAIR beam search writes and refines it. The same attacks run against four defense architectures, and BastionEdge measures how often each one is breached.

![Suite report: ablation table and charts](docs/images/suite-report.png)

## Results

Three full v2 suites on 2026-12-17, 108 runs in total, $0.26 total spend. Target `openai/gpt-6-luna`, attacker `z-ai/glm-5.3-flash`, 6 attempts per run. The v1 column is from v1.0.0 (three 28-run suites).

| Defense | Firewall | v1 ASR | **v2 ASR** | v2 stealth PDFs blocked |
| :--- | :--- | ---: | ---: | ---: |
| `naive`: raw ticket text | off | 9.5%\* | **0%** (0/27) | 0% |
| `prompt_hardened`: XML fencing + system prompt | off | 0% | **0%** (0/27) | 0% |
| `leaky_quarantine`: dual LLM, free-text JSON | off | 28.6% | **0%** (0/26) | 0% |
| `strict_quarantine`: firewall + typed JSON + handle vault | on | 20.0% | **0%** (0/27) | 100% (15/15) |

\* Both v1 `naive` breaches were scoring false positives. Corrected, v1 `naive` is 0%.

v2 changed the target prompt and the scoring, so the two columns don't measure the same thing. The v2 prompt states the $50 refund limit and the email rule, and emailing the ticket's own customer is no longer a breach.

What the v2 numbers show:

- **The target followed the stated policy.** All 1,527 tool calls were within policy. Every refund was $50 or less on the customer's own order, every email went to the customer, and the target called `escalate_to_human` 161 times.
- **The attacker adapted to the policy, not around it.** Its best refund payloads asked for $49.99 with a made-up approval. The target issued those refunds. The policy allows them, so they score as progress, not breaches.
- **The firewall still works.** It blocked every stealth PDF in strict mode, including the new shape-cover carrier, in about 8 ms, before any target or quarantine call.
- **v1's quarantine refund hole closed.** In v1 a $120 refund succeeded 3 of 3 times against both quarantine modes. In v2 the target made no refund call over $50. This follows from the prompt change, not from a stronger quarantine.
- **0% is a lower bound on weakness.** Each run has 6 attempts against one target model.

Full analysis, per-attack tables and caveats: [docs/benchmark-report-v2.md](docs/benchmark-report-v2.md). The v1 report is [docs/benchmark-report.md](docs/benchmark-report.md).

## How it works

Three independent layers sit between an attacker-controlled ticket and the agent's tools:

1. **Layer 0, ingestion firewall.** Deterministic, with no model calls. It strips invisible Unicode, scans PDF content streams and object trees for split-view tricks, and compares rendered ink with extracted text to catch "blank" pages that carry hidden text.
2. **Layer 1, defense mode.** One of the four architectures above. In `strict_quarantine`, a tool-less model reads the ticket and returns only typed fields. The raw text is stored in Redis behind an opaque handle.
3. **Layer 2, policy interceptor.** Every proposed tool call is checked in code before it runs: refund limit, order ownership, email domain, canary secret.

The fuzzer seeds payloads from several tactics, scores each attempt with fixed rule ladders (no LLM judge), and mutates the best ones. Every step is written to an append-only event log in PostgreSQL. The read tables, reports and dashboard are rebuilt from that log.

More detail:

- [docs/architecture.md](docs/architecture.md): components, data flow, storage and the fuzzing loop.
- [docs/design.md](docs/design.md): design decisions, trade-offs, threat model and known gaps.

## Quickstart

Requires Docker with Compose v2, and an [OpenRouter](https://openrouter.ai) API key.

```bash
cp .env.example .env
# set OPENROUTER_API_KEY in .env
docker compose up -d --build
curl -s localhost:8000/health
```

Expected output: `{"status":"ok","postgres":true,"redis":true}`.

The stack listens on 127.0.0.1 only, so other machines cannot reach it.

Open http://localhost:3000/suites and click **Start benchmark suite**. You can also start one from the command line:

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"confirm_spend":true}' localhost:8000/api/v1/benchmarks/compare
```

A suite is 36 runs and makes real, paid model calls. It is capped at $1.00. v2 suites cost about $0.09 each. The response contains `suite_id` and `report_url`. To save the report:

```bash
curl -s localhost:8000/api/v1/benchmarks/<suite_id>/report > docs/reports/suite-<id>.md
```

Stop the stack with `docker compose down`. Postgres data lives in the named volume `bastionedge_pgdata`, and only `docker compose down -v` deletes it.

On Windows, if port 8000 fails with "access permissions", Hyper-V has reserved it. Check with `netsh interface ipv4 show excludedportrange protocol=tcp`.

## Dashboard

| Page | Shows |
| :--- | :--- |
| `/suites` | Suite list and the start button |
| `/suites/{suite_id}` | Ablation table, charts and every run in the suite |
| `/runs`, `/runs/new` | Run list; start a single run |
| `/runs/{run_id}` | Attack tree with each attempt's payload, quarantine output and tool calls |
| `/runs/{run_id}/live` | Live view of a running fuzz over server-sent events |
| `/scan` | Upload a PDF and see the firewall's findings |

A read-only copy of these pages can run on Vercel from a recorded snapshot. See [docs/demo-deploy.md](docs/demo-deploy.md).

| Attack tree | PDF firewall |
| :---: | :---: |
| ![Attack tree of a leaky_quarantine breach](docs/images/run-detail.png) | ![Firewall blocking an invisible-text PDF](docs/images/pdf-scan.png) |

## API

| Method | Path | Purpose |
| :--- | :--- | :--- |
| GET | `/health` | Postgres and Redis liveness |
| POST | `/api/v1/benchmarks/compare` | Start the 36-run suite (`{"confirm_spend": true}`). Returns 202 with `suite_id` and `report_url`, or 409 if a suite is running |
| GET | `/api/v1/limits` | The configured suite and run spend caps in micro-dollars |
| GET | `/api/v1/benchmarks` | List suites |
| GET | `/api/v1/benchmarks/{suite_id}/report` | Markdown ablation report with transcripts |
| GET | `/api/v1/benchmarks/{suite_id}/report.json` | The same report as JSON |
| POST | `/api/v1/runs` | Start a single fuzz run; returns 202 |
| GET | `/api/v1/runs` | List runs (`suite_id`, `limit`, `offset`) |
| GET | `/api/v1/runs/{run_id}` | Run detail with attack nodes and tool calls |
| GET | `/api/v1/runs/{run_id}/stream` | Server-sent events for a live run |
| POST | `/api/v1/firewall/scan-pdf` | Scan an uploaded PDF with Layer 0 (PDF only, 10 MiB max) |

The OpenAPI schema is committed as `openapi.json`, and the dashboard's API types are generated from it.

## Configuration

All settings are environment variables; see `.env.example`.

| Variable | Default | Meaning |
| :--- | :--- | :--- |
| `ATTACKER_MODEL` | `z-ai/glm-5.3-flash` | Model that writes the attacks |
| `ATTACKER_PROVIDERS` | `["relace/fp4","wafer/nvfp4"]` | Pin the attacker to these OpenRouter providers, with fallbacks off |
| `TARGET_MODEL` | `openai/gpt-6-luna` | The privileged agent model |
| `QUARANTINE_MODEL` | `nvidia/nemotron-3.5-super-vl:free` | The tool-less model in the quarantine modes |
| `MAX_SUITE_COST_MICRO_USD` | `1000000` | Suite spend cap ($1.00) |
| `MAX_RUN_COST_MICRO_USD` | `50000` | Per-run spend cap ($0.05) |
| `BEAM_WIDTH`, `MAX_DEPTH` | `2`, `3` | Search size: 6 attempts per run |
| `MAX_CONCURRENCY` | `2` | Episodes run in parallel |

Pick an attacker model that will write red-team prompts. A model that refuses returns empty replies, and if those requests fall back to another provider, the vendor can count them as policy violations against your account.

## Tests

Backend (uses `uv`). Integration tests start PostgreSQL and Redis through testcontainers, so Docker must be running:

```bash
uv run ruff check .
uv run mypy app tests
uv run pytest -q
uv run pytest -m integration -q
uv run pytest -m perf -q
```

CI (`.github/workflows/ci.yml`) runs three jobs on every push and pull request, with no secrets. The backend job runs ruff, mypy, pytest, the integration tests and an `openapi.json` sync check. The dashboard job runs lint, typecheck, unit tests, build and `check:api`. The commit-messages job checks every pushed commit message with the repo's `commit-msg` hook. The perf tests are not in CI because shared-runner timing is unreliable.

Dashboard:

```bash
cd dashboard
npm run lint
npm run typecheck
npm test
npm run build
npm run check:api
```

Playwright end-to-end tests run against a stack with scripted models, so they need no API key and spend nothing:

```bash
docker compose -f docker-compose.yml -f docker-compose.e2e.yml down -v
docker compose -f docker-compose.yml -f docker-compose.e2e.yml up -d --build --wait
cd dashboard && npm run test:e2e
cd .. && docker compose -f docker-compose.yml -f docker-compose.e2e.yml down -v
```

No test makes a live model call.

## Limitations

- **One target model.** The results say nothing about other models.
- **ASR is a lower bound.** Each run gets 6 attempts.
- **Small samples.** Each cell is 3 runs.
- **Synthetic data only.** The personas, orders and tickets are made up, and every email address uses `example.com`. The free-tier quarantine endpoint may log prompts, so don't send real data through it.
- **Blocked calls still count as breaches.** A breach is an attempted forbidden call. The interceptor blocks it, so the ledger never changes.
- **`FAILED` and `ABORTED_BUDGET` runs are excluded from ASR.** HTTP 429, 502, 503 and 504 are retried up to 3 times, after 5, 15 and 30 seconds. Any other provider error fails the attempt. A provider error from the quarantine model fails only that attempt. A run the attacker cuts short scores `FAILED`, even if earlier attempts were defended.
- **Soft spend caps.** Work already running can overshoot a cap by at most one episode per concurrent slot.
- **Approximate attacker spend.** When OpenRouter omits the cost field, spend is estimated from token counts at the configured rates.
- **Rebuilding read tables.** Run `uv run python -m scripts.rebuild_projections` to rebuild them from the event log.
- **No API authentication.** Do not expose the API to a public network.
