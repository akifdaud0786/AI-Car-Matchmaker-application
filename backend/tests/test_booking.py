import pytest

from app.marketplace.db import all_cars
from app.mcp.booking.handler import BookingError, open_booking_form, submit_booking
from app.models.schemas import CarPreferences, SessionState


def _rent_state(conn) -> SessionState:
    cars = all_cars(conn)
    car = next(c for c in cars if c.available)
    state = SessionState(session_id="book-test")
    state.preferences = CarPreferences(intent="rent", location=car.location)
    state.selected_car_id = car.id
    return state


def test_valid_booking(conn):
    state = _rent_state(conn)
    form = {
        "name": "Asha Rao",
        "email": "asha@example.com",
        "phone": "9876543210",
        "pickup_location": "Delhi",
        "pickup_date": "2026-08-20",
        "return_date": "2026-08-23",
    }
    booking = submit_booking(conn, state, form)
    assert booking.name == "Asha Rao"
    assert booking.car_id == state.selected_car_id


def test_invalid_booking_missing_email_raises(conn):
    state = _rent_state(conn)
    form = {
        "name": "Asha Rao",
        "email": "",
        "phone": "9876543210",
        "pickup_location": "Delhi",
        "pickup_date": "2026-08-20",
        "return_date": "2026-08-23",
    }
    with pytest.raises(BookingError):
        submit_booking(conn, state, form)


def test_return_before_pickup_rejected(conn):
    state = _rent_state(conn)
    form = {
        "name": "Asha Rao",
        "email": "asha@example.com",
        "phone": "9876543210",
        "pickup_location": "Delhi",
        "pickup_date": "2026-08-23",
        "return_date": "2026-08-20",
    }
    with pytest.raises(BookingError):
        submit_booking(conn, state, form)


def test_unavailable_car_rejected(conn):
    cars = all_cars(conn)
    unavailable = next((c for c in cars if not c.available), None)
    if unavailable is None:
        pytest.skip("dataset happened to have no unavailable cars")
    state = SessionState(session_id="book-test-2")
    state.preferences = CarPreferences(intent="buy")
    state.selected_car_id = unavailable.id
    form = {"name": "A", "email": "a@example.com", "phone": "9876543210",
            "delivery_location": "Delhi"}
    with pytest.raises(BookingError):
        submit_booking(conn, state, form)


def test_open_booking_form_requires_selected_car(conn):
    state = SessionState(session_id="book-test-3")
    with pytest.raises(BookingError):
        open_booking_form(conn, state)
