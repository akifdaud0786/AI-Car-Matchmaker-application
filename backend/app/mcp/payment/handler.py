"""MCP App #2 handler: mock-only checkout. Never touches real payment rails."""
from __future__ import annotations

import random
import sqlite3

from app.marketplace.db import get_car_by_id
from app.mcp.payment.schema import checkout_schema
from app.models.schemas import PaymentInfo, SessionState

VALID_METHODS = {"UPI", "Credit Card", "Net Banking"}


class PaymentError(Exception):
    pass


def open_checkout(conn: sqlite3.Connection, state: SessionState) -> dict:
    if not state.booking:
        raise PaymentError("No booking on file yet.")
    car = get_car_by_id(conn, state.booking.car_id)
    if car is None:
        raise PaymentError("Car not found.")
    return checkout_schema(car, state.preferences, state.booking)


def submit_payment(state: SessionState, method: str, amount: float) -> PaymentInfo:
    """Mock-only: no card number/CVV is ever accepted here — the frontend
    never even sends them (see mcp/CheckoutApp.tsx)."""
    if method not in VALID_METHODS:
        return PaymentInfo(method="UPI", amount=amount, status="failed")
    txn_id = f"MOCK-TXN-{random.randint(100000, 999999)}"
    return PaymentInfo(method=method, amount=amount, status="paid", transaction_id=txn_id)
