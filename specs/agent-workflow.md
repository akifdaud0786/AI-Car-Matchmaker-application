# Agent Workflow

## Stage machine

```
INTERVIEW -> RESEARCH -> RANK -> RECOMMEND -> SELECT -> BOOK -> PAY -> CONFIRM
```

State transitions live in `SessionState.stage` (`app/state/session.py`). The
agent (`app/agents/orchestrator.py`) is called on every `/api/chat` message
and:

1. Loads `SessionState` for the `session_id` (creates one if new).
2. Runs `interview.extract_preferences(message, state)` — updates
   `CarPreferences` with any newly mentioned fields (LLM-assisted if
   `ANTHROPIC_API_KEY` set, else regex/keyword slot extraction). Already-filled
   fields are never overwritten by an empty extraction, satisfying "never
   forget information already provided."
3. Checks `interview.next_missing_question(prefs)`. If a required field is
   still missing, the agent returns exactly **one** follow-up question (never
   a wall of questions) plus an updated A2UI "interview progress" block.
4. Once all required fields are present, stage advances to `RESEARCH`: agent
   calls `tools.search_cars` + `tools.filter_cars` against SQLite, emits an
   A2UI "search progress" block (listings found → budget filter → availability
   filter → ranking).
5. Stage `RANK`: `agents/ranking.py` scores every filtered car (weighted
   formula, see `specs/architecture.md` §8 of the brief), sorts, takes top 5,
   generates a natural-language explanation per car.
6. Stage `RECOMMEND`: agent emits an A2UI "car catalogue" block; UI presents
   Select buttons.
7. User selects a car (`POST /api/chat` with a `select_car` action, or
   `POST /api/cars/{id}` selection endpoint) → stage `BOOK`. Agent opens MCP
   App #1 (booking form) pre-filled with the selected car + intent
   (buy/rent).
8. Booking form submit → `POST /api/booking` validates and stores
   `BookingInfo` on the session → stage `PAY`. Agent opens MCP App #2 (mock
   checkout) with the computed total.
9. Checkout submit → `POST /api/payment/mock` marks `payment_status="paid"`,
   generates `MOCK-TXN-######`, stage `CONFIRM`. Agent returns a confirmation
   message + summary card.

## Tool contracts (used by the agent, also unit-tested directly)

- `search_cars(prefs) -> list[Car]`
- `filter_cars(cars, prefs) -> list[Car]`
- `check_availability(car_id, date_range) -> bool`
- `get_car(car_id) -> Car | None`
- `compare_cars(car_ids: list[str]) -> ComparisonTable`

## LLM usage boundary
Only two things ever touch the LLM: (a) free-text preference extraction during
interview, (b) turning a ranked list into a one-paragraph natural-language
explanation. Search, filtering, scoring, and stage transitions are pure code —
deterministic, testable, and fast, per the brief's instruction not to
over-agentify simple transitions.
