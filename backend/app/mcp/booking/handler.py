"""MCP App #1 handler: opens the form, validates + persists submissions."""
from __future__ import annotations

import sqlite3
from datetime import date

from pydantic import ValidationError

from app.marketplace.db import get_car_by_id
from app.mcp.booking.schema import booking_form_schema
from app.models.schemas import BookingInfo, Car, CarPreferences, SessionState


class BookingError(Exception):
    pass


def open_booking_form(conn: sqlite3.Connection, state: SessionState) -> dict:
    if not state.selected_car_id:
        raise BookingError("No car selected yet.")
    car = get_car_by_id(conn, state.selected_car_id)
    if car is None:
        raise BookingError("Selected car no longer exists.")
    return booking_form_schema(car, state.preferences)


def submit_booking(conn: sqlite3.Connection, state: SessionState, form: dict) -> BookingInfo:
    if not state.selected_car_id:
        raise BookingError("No car selected.")
    car = get_car_by_id(conn, state.selected_car_id)
    if car is None or not car.available:
        raise BookingError("This car is no longer available.")

    is_rent = state.preferences.intent == "rent"
    try:
        if is_rent:
            pickup = form.get("pickup_date")
            ret = form.get("return_date")
            if pickup and ret:
                if date.fromisoformat(ret) <= date.fromisoformat(pickup):
                    raise BookingError("Return date must be after pickup date.")
            booking = BookingInfo(
                name=form.get("name", ""),
                email=form.get("email", ""),
                phone=form.get("phone", ""),
                car_id=car.id,
                intent="rent",
                delivery_or_pickup_location=form.get("pickup_location", ""),
                pickup_date=pickup,
                return_date=ret,
            )
        else:
            booking = BookingInfo(
                name=form.get("name", ""),
                email=form.get("email", ""),
                phone=form.get("phone", ""),
                car_id=car.id,
                intent="buy",
                delivery_or_pickup_location=form.get("delivery_location", ""),
            )
    except ValidationError as e:
        raise BookingError(f"Invalid booking details: {e.errors()[0]['msg']}") from e

    return booking
