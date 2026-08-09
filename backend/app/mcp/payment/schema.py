"""MCP App #2 — Mock Payment / Checkout schema."""
from __future__ import annotations

from app.models.schemas import BookingInfo, Car, CarPreferences


def checkout_schema(car: Car, prefs: CarPreferences, booking: BookingInfo) -> dict:
    is_rent = prefs.intent == "rent"
    if is_rent and prefs.rental_duration_days:
        amount = car.rental_price_per_day * prefs.rental_duration_days
        label = f"Rental: {prefs.rental_duration_days} days"
    elif is_rent:
        amount = car.rental_price_per_day
        label = "Rental: 1 day"
    else:
        amount = car.purchase_price
        label = "Purchase"

    return {
        "mcp_app": "checkout",
        "title": "Secure Checkout",
        "car_label": f"{car.brand} {car.model}",
        "line_item": label,
        "amount": amount,
        "currency": prefs.currency,
        "payment_methods": ["UPI", "Credit Card", "Net Banking"],
        "mock_notice": "This is a mock checkout. No real payment is processed.",
        "submit_action": "submit_payment",
    }
