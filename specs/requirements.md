# Requirements — AI Car Matchmaker (Amulate Summer Hackathon 2026)

## Problem
Users shopping for a car (to buy or rent) face too many listings, unclear
pricing, and no explanation of "why" a car fits them. This project builds a
conversational agent that interviews the user, searches a mock marketplace,
ranks results with a transparent scoring model, and takes the user through
booking and a mock checkout — all inside one chat surface.

## Functional Requirements

| ID | Requirement | Mapped Component |
|----|-------------|-------------------|
| FR-1 | Conversational interview collects: intent, use case, category, budget, date, rental duration, passengers, location, fuel, transmission, brand, features | `agents/interview.py` |
| FR-2 | Agent asks only for missing fields, never re-asks answered ones | `state/preferences.py`, `agents/interview.py` |
| FR-3 | Mock marketplace with 150+ listings, 10 categories, 15 brands | `marketplace/data_gen.py`, `data/cars.json` |
| FR-4 | Search/filter/rank tools: `search_cars`, `get_car`, `check_availability`, `filter_cars`, `compare_cars` | `tools/marketplace_tools.py` |
| FR-5 | Transparent weighted ranking algorithm, top ~5 matches, human-readable explanation per match | `agents/ranking.py` |
| FR-6 | Persistent session state across interview → search → recommendation → selection → booking → payment → confirmation | `state/session.py` |
| FR-7 | MCP App #1: booking/purchase form, rendered inline, validated | `mcp/booking/*` |
| FR-8 | MCP App #2: mock payment/checkout, rendered inline, fake transaction only | `mcp/payment/*` |
| FR-9 | A2UI-style dynamic UI descriptors for interview progress, search progress, catalogue, comparison | `a2ui/*`, `frontend/src/a2ui/*` |
| FR-10 | REST API: `/api/chat`, `/api/session`, `/api/session/{id}`, `/api/search`, `/api/cars/{id}`, `/api/booking`, `/api/payment/mock`, `/api/health` | `api/routes.py` |
| FR-11 | Tests covering state, marketplace, agent, booking, payment, API | `backend/tests/*` |
| FR-12 | Dockerized, `docker compose up --build` runs the whole stack | `Dockerfile`(x2), `docker-compose.yml` |

## Non-Functional Requirements
- No real payment processing, no real card data collection (masked input only, never persisted).
- Works with LLM (Anthropic API key) for natural-language interview parsing when
  `ANTHROPIC_API_KEY` is set; **falls back to a deterministic slot-filling parser**
  when no key is present, so the app is runnable/testable with zero external
  credentials (bonus requirement: "must still work if Langfuse/creds not configured").
- OpenTelemetry tracing wraps every agent stage; Langfuse export is optional.
- SQLite is the marketplace store; no external network calls required at runtime
  for the mock marketplace.

## Explicit Non-Goals
- No real car marketplace integration (mocked per hackathon rules).
- No real payment gateway (Stripe/Razorpay etc.) — explicitly forbidden by the brief.
- No production auth/user accounts — session-id based only, for demo purposes.
