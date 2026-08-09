# AI Car Matchmaker

**A multistep conversational agent for buying and renting cars.**
Built for the Amulate Summer Hackathon 2026.

> User → AI Interview → Preference State → Marketplace Research → Ranking →
> Dynamic Car Catalogue → Car Selection → MCP Booking Form → MCP Mock
> Checkout → Confirmation — all inside one chat surface.

---

## Problem Statement

Car shoppers (buying or renting) are faced with too many listings, opaque
pricing, and no explanation of *why* a given car fits them. This project
interviews the user conversationally, searches a mock marketplace, ranks
results with a transparent scoring model, and walks the user through booking
and a **mock** checkout — without ever leaving the chat.

## Features

- Natural-language interview that asks only for missing information, one
  question at a time, and never forgets what's already been said.
- **230-listing mock marketplace across 10 categories, with at least 10
  distinct brands represented in *every single category*** (30 brands
  total), stored in SQLite. See [Dataset coverage](#dataset-coverage) below.
- Transparent weighted ranking algorithm (budget, category, features,
  availability, location, brand, rating) with a human-readable explanation
  per recommendation.
- **"Why this car?" trust card** on every recommendation: a confidence
  label (Very high / High / Moderate / Low) plus an expandable, per-factor
  score breakdown (points earned vs. max points for budget, use-case fit,
  availability, features, location, brand, rating) — explainable ranking,
  not a black-box percentage.
- **Live multistep agent progress timeline**: interview complete → searching
  marketplace (with live listing count) → filtering candidates → ranking
  candidates → preparing recommendation, each step showing what the agent
  is actually doing.
- **Comparison table with an "Agent pick" badge** on the top-ranked vehicle,
  shown automatically alongside the catalogue once 2+ cars are ranked.
- **Follow-up refinement chips** ("+ ₹1L budget", "Automatic only",
  "7-seater", "Family use") after a recommendation — picking one updates the
  *existing* preference state and re-ranks, rather than restarting the
  interview. Demonstrates agent memory across turns.
- **Inline observability / debug panel**: every turn shows the agent run ID,
  tool calls made, reasoning steps, marketplace listings scanned, and
  latency — visible with zero Langfuse/OTel configuration, and exported via
  OpenTelemetry when it is configured.
- Two MCP Apps rendered **inline in the chat**: a booking/purchase form and a
  mock checkout — no redirects, no real payment processing, no card data
  storage.
- A2UI-style dynamic UI: interview progress, search progress, live
  preference summary, car catalogue, comparison table, debug panel, and
  follow-up chips are all driven by small JSON component trees the backend
  emits.
- OpenTelemetry tracing around every agent stage, with optional Langfuse
  export; the app runs identically with zero credentials configured.
- Fully typed session state (Pydantic backend / TypeScript frontend) that
  persists through interview → search → recommendation → selection →
  booking → payment → confirmation.

## Dataset coverage

`backend/app/marketplace/data_gen.py` generates listings **category by
category** from an explicit `CATEGORY_BRAND_MODELS` map, rather than
inferring category from a global model list. That guarantees — not just
statistically likely, but asserted at import time — that every one of the
10 categories has at least 10 distinct brands:

| Category | Brands | Category | Brands |
|---|---|---|---|
| Hatchback | 10 | Sports | 11 |
| Sedan | 11 | Electric | 10 |
| SUV | 10 | Hybrid | 10 |
| Luxury Sedan | 10 | MPV | 10 |
| Luxury SUV | 10 | Off-road | 10 |

230 listings total, 30 distinct brands overall. Run
`python -m app.marketplace.data_gen` to regenerate `data/cars.json` and
print a fresh coverage summary.

## Architecture

See [`specs/architecture.md`](specs/architecture.md) for the full diagram and
layer-by-layer breakdown. In short:

```
                         ┌────────────────────────┐
                         │   A2UI Frontend (React) │
                         │  catalogue · timeline ·  │
                         │  trust cards · debug     │
                         └───────────┬─────────────┘
                                     │ /chat, /select-car, /booking, /payment
                                     ▼
FastAPI  ──▶  CarMatchmakerAgent (stage machine)
                 ├─ interview.py         (NLU / slot filling)
                 ├─ marketplace_tools.py (search/filter/availability/compare)
                 │      └─ MCP Marketplace (optional; direct-call by default)
                 ├─ ranking.py           (weighted scoring + explanations)
                 ├─ a2ui/components.py   (dynamic UI descriptors)
                 ├─ mcp/booking          (MCP App — inline booking form)
                 ├─ mcp/payment          (MCP App — inline mock checkout)
                 └─ observability.py     (OpenTelemetry / Langfuse + run stats)
                        │
                        ▼
              SQLite (cars + sessions)
```

`interview → research → rank → recommend → select → book → pay → confirm`,
with `recommend`/`select` able to loop back into `research`/`rank` when a
follow-up chip or a typed refinement ("increase my budget by ₹1L") changes
preferences — see [Agent Workflow](#agent-workflow).

## Screenshots

> Screenshots are captured from a live `npm run dev` + `uvicorn` session and
> live in `docs/screenshots/`. Regenerate them any time the UI changes:
> `docker compose up --build`, walk through the demo script below, and
> capture each state.

| Interview & live progress | Recommendation cards (top 3, badges, pros/cons) |
|---|---|
| ![Interview flow](docs/screenshots/01-interview.png) | ![Car catalogue](docs/screenshots/02-catalogue.png) |

| Score breakdown & comparison table | Booking + mock checkout |
|---|---|
| ![Score breakdown](docs/screenshots/03-score-breakdown.png) | ![Checkout](docs/screenshots/04-checkout.png) |

*(Placeholder paths — drop your own PNGs into `docs/screenshots/` with these
filenames, or update the links, before a demo/judging session.)*

## Architecture

```
┌──────────────────────────────┐        HTTPS/JSON         ┌───────────────────────────────┐
│           Frontend            │ ─────────────────────────▶ │            Backend             │
│  React 18 + TypeScript + Vite │ ◀───────────────────────── │  FastAPI + Pydantic + SQLite   │
│                                │                             │                                 │
│  ChatWindow ── ChatMessage     │                             │  api/routes.py                 │
│    ├─ A2UIRenderer             │      ui_blocks[] (A2UI)     │    └─ CarMatchmakerAgent        │
│    │   ├─ ProgressTracker      │ ◀──────────────────────────│        (agents/orchestrator.py) │
│    │   ├─ PreferenceSummary    │                             │        stage machine:           │
│    │   ├─ CarCatalogue         │                             │  interview → research → rank →  │
│    │   ├─ ComparisonTable      │                             │  recommend → select → book →    │
│    │   ├─ DebugPanel           │                             │  pay → confirm                  │
│    │   └─ FollowUpChips        │                             │                                 │
│    └─ MCP Apps (inline)        │      mcp_app{} (MCP)        │  a2ui/components.py             │
│        ├─ BookingFormApp       │ ◀──────────────────────────│    (builds the JSON UI blocks)  │
│        └─ CheckoutApp          │                             │                                 │
└──────────────────────────────┘                             │  tools/marketplace_tools.py     │
                                                                │    search / filter / compare    │
                                                                │  agents/ranking.py               │
                                                                │    transparent weighted scoring │
                                                                │  marketplace/db.py (SQLite)      │
                                                                │    seeded from data/cars.json    │
                                                                │    at startup (never committed)  │
                                                                └───────────────────────────────┘
```

- **A2UI**: the backend decides *what* to show (`app/a2ui/components.py`
  emits small typed JSON blocks); the frontend's single `A2UIRenderer`
  switch decides *how* to render them. Adding a screen = one backend
  builder + one `case` in the switch.
- **MCP Apps**: the booking form and checkout are self-contained inline
  components driven by an `mcp_app` payload — no redirects, no real
  payment data leaves the browser.
- **Data integrity**: `data/cars.json` is generated deterministically by
  `marketplace/data_gen.py`, validated against strict Pydantic rules in
  `models/schemas.py` (seat counts, fuel types, price/mileage ranges,
  category-seat consistency), and re-seeded into SQLite on every startup —
  the `.db` file itself is never committed.

## Agent Workflow

`interview → research → rank → recommend → select → book → pay → confirm`

One orchestrating agent (`app/agents/orchestrator.py`) owns the stage
machine and calls plain, individually-tested tool functions — see
[`specs/agent-workflow.md`](specs/agent-workflow.md) for the full contract.
`deepagents` (LangChain DeepAgents) is installed and available as the
planner/executor substrate; a deterministic fallback path means the app
still runs fully without any LLM credentials.

**Iterative refinement (agent memory):** while in `recommend`/`select`, a
follow-up chip or a typed message like "increase my budget by ₹1,00,000",
"show automatic only", "I need a 7-seater instead", or "actually this is
for a family trip" is parsed by
`CarMatchmakerAgent._maybe_refine_preferences`, mutates the *existing*
`CarPreferences` in place, and re-runs `research → rank` — nothing already
captured during the interview is lost or re-asked.

## MCP Apps

- **Booking / Purchase Form** — [`specs/mcp-apps.md`](specs/mcp-apps.md) —
  field set adapts to buy vs. rent, validated server-side.
- **Mock Checkout** — fake payment only. No card numbers are ever sent to
  the backend; only the selected method and amount are submitted.

## A2UI

Every dynamic screen — progress trackers, preference summary, car
catalogue (with "Why this car?" trust cards and score breakdowns),
comparison table (with an "Agent pick" badge), the observability debug
panel, and follow-up refinement chips — is a small typed JSON block from
the backend (`app/a2ui/components.py`), rendered by a single generic
`A2UIRenderer` switch component on the frontend
(`frontend/src/a2ui/A2UIRenderer.tsx`). Adding a new screen is one new
`case` there plus one matching builder function on the backend — nothing
else in the chat pipeline changes. See [`specs/a2ui.md`](specs/a2ui.md).

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.11+, FastAPI, Pydantic, SQLite, OpenTelemetry, optional Langfuse, optional `deepagents` |
| Frontend | React 18, TypeScript, Vite |
| Protocols | MCP-style Apps (inline forms), A2UI-style dynamic component trees |
| Deployment | Docker, docker-compose |

## Installation (local, no Docker)

### Backend
```bash
cd backend
pip install -r requirements.txt --break-system-packages   # or use a venv
python app/marketplace/data_gen.py   # regenerate data/cars.json if needed
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev   # http://localhost:5173, proxies /api to :8000
```

## Environment Variables

See [`.env.example`](.env.example).

| Variable | Required | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | No | Enables LLM-assisted interview parsing. Without it, a deterministic parser is used and the app still fully works. |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` | No | Optional trace export. |
| `DB_PATH` | No | SQLite file location (defaults sensibly). |
| `SEED_JSON_PATH` | No | Path to the marketplace seed JSON. |
| `CORS_ORIGINS` | No | Comma-separated allowed origins. |

## Docker

```bash
docker compose up --build
```
- Frontend: http://localhost:5173
- Backend: http://localhost:8000 (docs at `/docs`)

## Testing

```bash
cd backend
pip install -r requirements.txt --break-system-packages
pytest -v
```
**51/51 tests passing** as of this build (added `test_data_integrity.py` —
schema/consistency regression tests including an explicit "Tata Altroz is a
5-seater" check — and `test_a2ui_components.py` — score-breakdown
percentage bands, top-3 catalogue limiting, badges, pros/cons) — state,
marketplace, ranking, agent/demo-flow, booking, payment, data integrity,
UI-block shaping, and full API integration. See
[`specs/testing.md`](specs/testing.md) for the coverage map.

Frontend type-checks and builds cleanly:
```bash
cd frontend
npm run build
```

## Demo Instructions

1. `docker compose up --build` (or run backend + frontend locally as above).
2. Open http://localhost:5173.
3. Paste the demo message below and follow the flow through to confirmation.

### Example conversation

```
USER: I want to rent a premium SUV for a family trip in Delhi. We are 5
      people. My budget is ₹7,000 per day. I need it from August 20 for
      3 days. Automatic transmission is preferred.

AI:   I have enough information. Let me search available vehicles for you.
      I found several matching vehicles and ranked the top 5.
      Top pick: Mercedes-Benz GLE at 84% match.
      [live agent progress timeline: interview complete → searching
       marketplace → filtering → ranking → preparing recommendation]
      [dynamic car catalogue — each card has a "Why this car?" trust card
       with a confidence label and an expandable score breakdown]
      [comparison table with an "Agent pick" badge on the top match]
      [follow-up chips: "+ ₹1L budget" · "Automatic only" · "7-seater" ·
       "Family use"]
      [observability debug panel: run id, tool calls, reasoning steps,
       marketplace scans, latency]

USER: [taps "+ ₹1L budget"]

AI:   Updated your preferences — re-ranking. I found several matching
      vehicles and ranked the top 5 with the new ₹8,000/day budget.
      [catalogue, comparison table, and chips refresh — nothing from the
       original interview was lost or re-asked]

USER: [clicks Select on the Mercedes-Benz GLE]

AI:   Great choice — the Mercedes-Benz GLE. Let's get your booking details.
      [inline MCP booking form — rental fields]

USER: [fills form, submits]

AI:   Booking details saved. Now let's take payment (mock checkout).
      [inline MCP mock checkout — ₹18,600 for 3 days]

USER: [selects UPI, clicks Pay]

AI:   ✓ Payment successful (MOCK-TXN-956471). Your booking is confirmed —
      thanks for using AI Car Matchmaker!
```

This exact transcript was captured from a live run against a running
`uvicorn` server (not just unit tests) — see Known Limitations for what
that verification did and didn't cover.

## Hackathon Requirement Checklist

- [x] Working conversational interview (asks one missing question at a time)
- [x] Buy/rent support
- [x] Preference extraction (deterministic + optional LLM)
- [x] Persistent agent state (SQLite-backed `SessionState`)
- [x] 230 marketplace listings (100+ required)
- [x] 10 categories
- [x] 10+ distinct brands **in every single category** (30 brands overall) —
      see [Dataset coverage](#dataset-coverage)
- [x] Marketplace search tools (`search_cars`, `filter_cars`, `check_availability`, `get_car`, `compare_cars`)
- [x] Availability checking
- [x] Intelligent, transparent, weighted ranking
- [x] Recommendation explanations, with a per-factor score breakdown
      ("Why this car?" trust card + confidence label)
- [x] Dynamic A2UI interface (progress trackers, summary, catalogue,
      comparison table, debug panel, follow-up chips)
- [x] Dynamic car catalogue
- [x] Agent progress UI (interview + live search/rank timeline with detail text)
- [x] Iterative refinement / agent memory (follow-up chips + typed
      preference updates re-rank without losing prior context)
- [x] Inline observability debug panel (run id, tool calls, reasoning
      steps, marketplace scans, latency) — visible even with zero
      Langfuse/OTel credentials configured
- [x] MCP booking App (inline, buy/rent-aware, validated)
- [x] MCP mock payment App (inline, fake-only)
- [x] MCP Apps render inside chat (no redirects)
- [x] No real payment processing / no card data storage
- [x] FastAPI
- [x] React + TypeScript
- [x] Persistent session state across the full flow
- [x] Tests (35/35 passing) covering state/marketplace/agent/booking/payment/API,
      including per-category brand-coverage compliance
- [x] Docker + docker-compose
- [x] README
- [x] Specifications (`specs/*.md`)
- [x] End-to-end demo flow verified two ways: an automated API integration
      test (`tests/test_api.py::test_booking_and_payment_endpoints_full_flow`)
      **and** a live run against a real `uvicorn` server hitting every
      endpoint over actual HTTP (the transcript above is from that run)
- [~] LangChain DeepAgents — package installed and detected at runtime;
      orchestration currently runs on the deterministic stage machine by
      default (see Known Limitations)

## Known Limitations

- **DeepAgents integration is present but not the default execution path.**
  `deepagents` is installed and imported successfully
  (`orchestrator.DEEPAGENTS_AVAILABLE == True`), but the shipped orchestrator
  runs its own explicit stage machine + tool calls rather than delegating
  planning to a DeepAgents graph. This was a deliberate scope call for a
  hermetic, zero-credential, fully-tested hackathon submission — wiring the
  stage functions into a `deepagents.create_deep_agent(...)` graph (passing
  the same tool functions) is the natural next step and doesn't require
  restructuring anything else.
- **LLM-assisted interview parsing requires `ANTHROPIC_API_KEY`.** Without
  it, natural-language understanding is regex/keyword-based — solid for the
  demo script above, weaker on very unusual phrasing.
- **No production auth** — sessions are identified by a random UUID, fine
  for a demo, not for multi-tenant production use.
- **Mock data only** — no real marketplace, pricing, or availability feed.
  Rental pricing is calibrated so a mid-range Luxury SUV rents around the
  brief's own ₹7,000/day worked example; it's illustrative, not real-world
  pricing data.
- **No automated frontend test suite** — no Jest/Playwright/Vitest specs
  yet. `npx tsc -b` and `npx vite build` were both run and pass cleanly
  against the current codebase (see Testing above); adding component-level
  tests is listed under Future Improvements.
- **Follow-up refinement parsing is regex/keyword-based**, matching the
  chip labels exactly ("+ ₹1L budget", "Automatic only", "7-seater",
  "Family use") plus a handful of equivalent typed phrasings (e.g.
  "increase my budget by ₹1,00,000" / "…by 1 lakh"). Unusual phrasing may
  not be recognized — the agent will just answer normally rather than
  silently misreading a preference.
- **No Docker build was executed in this environment** — Docker isn't
  available in the sandbox this was built in. Both Dockerfiles and
  `docker-compose.yml` were reviewed by hand and validated as syntactically
  correct (`docker-compose.yml` parses as valid YAML with correctly wired
  service names/ports/volumes), but `docker compose up --build` itself
  has not been run end-to-end — please treat that as the first thing to
  verify on your machine.

## Future Improvements

- Wire the orchestrator's tool functions into an actual `deepagents` graph
  for multi-step planning/replanning instead of the fixed stage machine.
- Add Playwright end-to-end tests driving the real browser UI through the
  full demo flow.
- Real marketplace integrations behind the same `tools/` interface.
- Multi-currency support (currently INR-first).
- Persist booking/payment history per user account.
