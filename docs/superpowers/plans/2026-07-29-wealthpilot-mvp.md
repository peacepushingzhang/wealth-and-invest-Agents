# WealthPilot MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local-first, evidence-governed personal investment multi-agent MVP for
A-shares, US equities, and ETFs.

**Architecture:** A FastAPI and SQLite backend owns domain contracts, evidence governance,
provider routing, agent orchestration, and persisted runs. A restrained Next.js workspace
consumes the API. TradingAgents remains an adjacent, optional research kernel behind a
gateway so the upstream repository is not modified.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic 2, SQLAlchemy, LangGraph, pytest, Ruff,
Next.js, TypeScript, Vitest, Testing Library, Playwright.

---

### Task 1: Repository and project scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/wealthpilot/`
- Create: `frontend/`
- Create: `.env.example`

- [ ] Initialize the independent repository and isolated worktree.
- [ ] Add Python and web scaffolding.
- [ ] Install locked dependencies.
- [ ] Run empty baseline test, lint, and build commands.

### Task 2: Domain contracts and evidence governance

**Files:**
- Create: `tests/domain/test_models.py`
- Create: `tests/domain/test_evidence_policy.py`
- Create: `src/wealthpilot/domain/models.py`
- Create: `src/wealthpilot/domain/evidence.py`

- [ ] Write failing model validation tests.
- [ ] Implement minimal Pydantic contracts.
- [ ] Write failing temporal and source precedence tests.
- [ ] Implement evidence eligibility, conflict resolution, and `NO_DATA`.
- [ ] Run the focused and full backend suites.

### Task 3: Agent Registry and workflows

**Files:**
- Create: `tests/agents/test_registry.py`
- Create: `tests/graphs/test_workflows.py`
- Create: `src/wealthpilot/agents/registry.py`
- Create: `src/wealthpilot/graphs/workflows.py`

- [ ] Write failing registry completeness and permission tests.
- [ ] Implement the eighteen stable Agent definitions.
- [ ] Write failing daily, weekly, and security workflow routing tests.
- [ ] Implement deterministic routing and structured findings.
- [ ] Verify checkpoint-safe partial failure behavior.

### Task 4: Providers and TradingAgents gateway

**Files:**
- Create: `tests/providers/test_providers.py`
- Create: `src/wealthpilot/providers/`
- Create: `src/wealthpilot/adapters/tradingagents.py`

- [ ] Write provider contract and fallback tests.
- [ ] Implement manual official-document, SEC, FRED, Tushare, and yfinance adapters.
- [ ] Implement explicit `NO_DATA`, authentication, rate-limit, and stale-data responses.
- [ ] Implement optional TradingAgents import and health reporting.
- [ ] Verify no provider silently changes the requested source.

### Task 5: Persistence, API, and scheduling

**Files:**
- Create: `tests/api/test_api.py`
- Create: `src/wealthpilot/storage.py`
- Create: `src/wealthpilot/api.py`
- Create: `src/wealthpilot/scheduler.py`

- [ ] Write failing portfolio, IPS, run, evidence, decision, and isolation API tests.
- [ ] Implement SQLite repositories and FastAPI routes.
- [ ] Implement daily 07:30 and Sunday 20:00 schedule definitions.
- [ ] Verify Live and Demo databases cannot cross-read.

### Task 6: Frontend workspace

**Files:**
- Create: `frontend/src/app/`
- Create: `frontend/src/components/`
- Create: `frontend/src/lib/`
- Create: `frontend/src/**/*.test.tsx`

- [ ] Define the visual, content, and interaction theses before component work.
- [ ] Write failing navigation, evidence inspector, Agent Registry, and responsive tests.
- [ ] Build overview, portfolio, intelligence, research, decisions, agents, and source settings.
- [ ] Add restrained transitions with reduced-motion support.
- [ ] Verify keyboard navigation, color contrast, mobile layout, and API error states.

### Task 7: End-to-end verification and documentation

**Files:**
- Create: `frontend/e2e/weekly-review.spec.ts`
- Create: `docs/AGENT_CATALOG.md`
- Create: `docs/RUNBOOK.md`

- [ ] Write the failing portfolio-to-decision E2E scenario.
- [ ] Add deterministic Demo fixtures and make the E2E pass.
- [ ] Document each Agent's input, output, activation, sources, and modification boundary.
- [ ] Run pytest, Ruff, Vitest, ESLint, Next build, and Playwright from a clean state.
- [ ] Inspect the final diff and preserve the feature branch for user review.
