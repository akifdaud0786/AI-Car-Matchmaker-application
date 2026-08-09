# A2UI (Agent-to-UI)

The agent never hardcodes HTML. Every dynamic screen is a small JSON
component tree (`app/a2ui/components.py`) with a `type` discriminator:

- `progress_tracker` — used for interview progress and search progress.
  `{"type": "progress_tracker", "title": str, "steps": [{"label": str, "status": "done"|"active"|"pending"}]}`
- `preference_summary` — the live "YOUR REQUIREMENTS" panel.
  `{"type": "preference_summary", "fields": [{"label": str, "value": str}]}`
- `car_catalogue` — the ranked recommendation grid.
  `{"type": "car_catalogue", "cars": [CarCard, ...]}` where `CarCard` includes
  brand/model/year/category/price/rating/match_score/features/availability/
  why_it_matches/car_id.
- `comparison_table` — side-by-side of user-selected cars.

`frontend/src/a2ui/A2UIRenderer.tsx` is a single generic switch component that
maps each `type` to a React component. Adding a new screen means adding one
backend builder function + one frontend case — the rest of the chat pipeline
is untouched, which is the point of A2UI (agent decides *what* to show,
frontend owns *how* it looks).
