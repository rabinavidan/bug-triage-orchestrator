# Bug Triage Orchestrator - working rules

## Goal
Mini POC: AI bug triage that proves the root cause with an experiment (delta debugging on HAR), with human approval. See README for the architecture and build order.

## Stack
Python 3.12, FastAPI, LangGraph, Postgres, Playwright (Python), Docker Compose. Free local LLM (Qwen3 8B via Ollama) with a deterministic mock for CI.

## Rules
- Build one step of the README build order at a time; each step ends with its "done when" test passing.
- Postgres app tables are the source of truth; LangGraph checkpoints are only an execution cursor.
- Agents get read-only or sandboxed tools only. No agent may change an approval.
- Every external side effect (Jira draft, Slack message) goes through the outbox and is idempotent.
- No paid APIs. No writes to real Jira or Slack. Secrets only from env vars.
- Never claim a test passed without running it; paste the real output.
- Keep it simple: no extra services, no n8n or Langflow, no vector DB unless evals prove it is needed.
