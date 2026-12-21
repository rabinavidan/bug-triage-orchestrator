# Bug Triage Orchestrator

[![CI](https://github.com/rabinavidan/bug-triage-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/rabinavidan/bug-triage-orchestrator/actions/workflows/ci.yml)

Project site: https://rabinavidan.github.io/bug-triage-orchestrator/

AI bug triage that **proves** its answer instead of guessing.

Most AI triage tools explain a failure from its logs, which is correlation. This project adds one step: a Proof agent runs an experiment for each hypothesis. It replays the failing Playwright test against recorded network traffic (HAR) and swaps one response at a time from the last passing run (delta debugging). The response whose swap makes the test pass is the proven cause. A human approves before any Jira draft or Slack message goes out.

## Architecture

1. **PR test failure** - the runner collects the Playwright trace, HAR and logs.
2. **One gate (rules, no LLM)** - infra failure or main already red → route to DevOps or link the incident.
3. **Supervisor agent + 3 specialists** - Evidence (traces, diffs), History (Jira via MCP), Proof (experiments).
4. **Report node** - template, one LLM call, owner and SLA from policy.
5. **`interrupt()`** - a human approves, rejects or requests changes.
6. **Jira draft, PR comment and Slack** - created once through a transactional outbox.

Everything runs locally in Docker Compose on free models (Qwen3 8B via Ollama, a deterministic mock in CI).

## Build order

| Step | What | Done when | Status |
| --- | --- | --- | --- |
| 1 | Compose, demo app with injectable faults, 3 Playwright tests, HAR recording | tests green, fault turns one red, HAR saved | done |
| 2 | `gate.py` + `issue_search.py` | unit tests per rule | next |
| 3 | `proof_agent.py` (delta debugging) | finds the injected fault from HAR alone | |
| 4 | `graph.py` - supervisor, agents, `interrupt()`, Postgres | survives a worker restart | |
| 5 | `api.py` + approval page, outbox, Slack | exactly one draft | |
| 6 | `evals/` with fault injection | accuracy report per model | |

## Quick start

```bash
make up            # start the demo app on http://localhost:8080
make test-unit     # unit tests (no Docker)
make test-e2e      # Playwright tests in Docker; HAR + trace in artifacts/<run id>/
make demo-fail     # a green run, then a run with /api/pricing returning 500
```

### Without Docker

```bash
pip install -r runner/requirements.txt uvicorn
python -m playwright install chromium
(cd demo-app && uvicorn app.main:app --port 8080) &
RUN_ID=green python -m pytest tests/e2e -q
```

## Fault injection

The demo app has faults you can switch on, so every failure has a known cause:

| Fault | Effect | Test that fails |
| --- | --- | --- |
| `pricing_500` | `/api/pricing` returns 500 | `test_total_is_calculated` |
| `cart_empty` | `/api/cart` returns no items | `test_cart_lists_items` |
| `slow_user` | `/api/user` takes 3 s | flaky-style timing issues |

```bash
curl -X POST localhost:8080/__faults -H 'content-type: application/json' -d '{"pricing_500": true}'
curl -X POST localhost:8080/__faults/reset
```

## Safety

- Agents only read, or experiment in a sandbox. They have no tool that changes an approval.
- Jira: drafts only. Slack: an incoming webhook to a test channel, off unless `SLACK_WEBHOOK_URL` is set.
- Use a free Jira Cloud site with fake data or the JSON fixtures, never an employer's Jira or Slack.
