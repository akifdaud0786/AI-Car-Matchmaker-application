# Testing

Run with:
```bash
cd backend
pip install -r requirements.txt --break-system-packages
pytest -v
```

## Coverage map

| File | Covers |
|------|--------|
| `tests/test_state.py` | preference persistence, partial updates never erase filled fields, stage transitions |
| `tests/test_marketplace.py` | seed size (150+), category/brand counts, search, filter, availability |
| `tests/test_ranking.py` | scoring weights sum to 100, top-5 ordering, explanation text present |
| `tests/test_agent.py` | interview asks one missing question at a time, doesn't re-ask answered fields, full demo-flow message understood |
| `tests/test_booking.py` | valid booking, invalid booking (missing field), booking an unavailable car rejected |
| `tests/test_payment.py` | mock success path, mock failure path (bad method), no raw card data accepted/stored |
| `tests/test_api.py` | `/api/health`, `/api/chat`, `/api/search`, `/api/booking`, `/api/payment/mock` |

CI-equivalent: all tests run against an in-memory/temp SQLite DB created fresh
per test session (see `tests/conftest.py`), so `pytest` is hermetic and needs
no external services or API keys.
