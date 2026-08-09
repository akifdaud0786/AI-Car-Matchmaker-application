"""MCP App #1 — Booking / Purchase Form schema."""
from __future__ import annotations

from app.models.schemas import Car, CarPreferences


def booking_form_schema(car: Car, prefs: CarPreferences) -> dict:
    """Returns an MCP UI-resource-style descriptor: enough for a generic
    renderer to build a form, with server-side validation duplicated in
    handler.py (never trust the client)."""
    is_rent = prefs.intent == "rent"
    fields = [
        {"name": "name", "label": "Full Name", "type": "text", "required": True},
        {"name": "email", "label": "Email", "type": "email", "required": True},
        {"name": "phone", "label": "Phone", "type": "tel", "required": True},
    ]
    if is_rent:
        fields += [
            {"name": "pickup_location", "label": "Pickup Location", "type": "text",
             "required": True, "default": prefs.location or ""},
            {"name": "pickup_date", "label": "Pickup Date", "type": "date",
             "required": True, "default": prefs.target_date or ""},
            {"name": "return_date", "label": "Return Date", "type": "date", "required": True},
        ]
    else:
        fields += [
            {"name": "delivery_location", "label": "Delivery Location", "type": "text",
             "required": True, "default": prefs.location or ""},
        ]

    return {
        "mcp_app": "booking_form",
        "title": "Purchase Details" if not is_rent else "Rental Details",
        "car": {
            "car_id": car.id,
            "label": f"{car.brand} {car.model} ({car.year})",
            "price": car.purchase_price if not is_rent else car.rental_price_per_day,
        },
        "intent": prefs.intent,
        "fields": fields,
        "submit_action": "submit_booking",
    }
