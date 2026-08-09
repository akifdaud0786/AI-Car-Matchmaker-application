# MCP Apps

Two MCP Apps are implemented, each as: a JSON Schema describing the UI
resource, a render-time payload (pre-filled values), and a submit tool.

## App 1 — Booking / Purchase Form (`app/mcp/booking`)

- `schema.py`: `BookingFormSchema` — field set differs for rent vs buy per the
  brief (rent adds pickup/return date; buy uses delivery location only).
- `handler.py`: `open_booking_form(session)` returns the MCP UI resource
  descriptor consumed by `frontend/src/mcp/BookingFormApp.tsx`; `submit_booking`
  validates (required fields, email format, phone format, return date after
  pickup date, car still available) and writes `BookingInfo` to the session.
- Rendered **inline in the chat transcript**, never a redirect/new tab.

## App 2 — Mock Payment / Checkout (`app/mcp/payment`)

- `schema.py`: `CheckoutSchema` — amount, method (UPI / Credit Card / Net
  Banking), masked card fields.
- `handler.py`: `open_checkout(session)` computes total (rental_price_per_day ×
  days, or purchase_price) and returns the UI resource; `submit_payment`
  **never stores raw card data** (frontend masks input and the field isn't
  even part of the payload sent to the backend — only `method` and `amount`
  are submitted), always succeeds in mock mode, generates
  `MOCK-TXN-<6 digits>`.
- Rendered inline via `frontend/src/mcp/CheckoutApp.tsx`.

## Safety
Both apps are labeled mock in the UI copy. No outbound network calls are made
by either handler. No real payment processor SDK is referenced anywhere in
the codebase.
