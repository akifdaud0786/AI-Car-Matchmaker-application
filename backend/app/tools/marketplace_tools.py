"""Marketplace tools: search_cars, get_car, check_availability, filter_cars,
compare_cars. These are plain, testable functions — the agent calls them as
tools; they never call the LLM themselves.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime

from app.marketplace.db import all_cars, get_car_by_id
from app.models.schemas import Car, CarPreferences
from app.observability import record_marketplace_scan, record_tool_call


def search_cars(conn: sqlite3.Connection, prefs: CarPreferences) -> list[Car]:
    """Broad initial search: category only. Location is treated as a soft
    ranking preference (10% weight per specs/architecture.md), not a hard
    filter here — hard-filtering on both category AND location left as few
    as 1 candidate car per combination in a 160-listing dataset, which
    produced misleadingly over-budget "top picks". Budget/availability are
    applied afterwards by filter_cars; location match still shapes the
    final ranking via ranking.py."""
    record_tool_call()
    cars = all_cars(conn)
    record_marketplace_scan(len(cars))
    if prefs.category:
        results = [c for c in cars if c.category.lower() == prefs.category.lower()]
        if results:
            return results
    return cars


def filter_cars(cars: list[Car], prefs: CarPreferences) -> list[Car]:
    """Hard filters: budget, passengers, fuel, transmission, availability.
    If the strict budget cap leaves nothing, we progressively relax the
    budget headroom (never location/category) rather than silently
    returning cars that are wildly over budget — the ranking explanation
    should never claim "fits your budget" for a car that doesn't."""
    record_tool_call()

    def _apply(headroom: float) -> list[Car]:
        out = []
        for c in cars:
            if not c.available:
                continue
            if prefs.passengers and c.seats < prefs.passengers:
                continue
            if prefs.fuel_type and prefs.fuel_type.lower() != c.fuel_type.lower():
                continue
            if prefs.transmission and prefs.transmission.lower() != c.transmission.lower():
                continue
            if prefs.budget_max:
                price = c.rental_price_per_day if prefs.intent == "rent" else c.purchase_price
                if price > prefs.budget_max * headroom:
                    continue
            out.append(c)
        return out

    for headroom in (1.10, 1.30, 1.60, 2.0):
        result = _apply(headroom)
        if result:
            return result
    # Nothing at all matches passengers/fuel/transmission/availability even
    # ignoring budget entirely — relax budget fully rather than show empty.
    return [c for c in cars if c.available and
            (not prefs.passengers or c.seats >= prefs.passengers)] or cars


def check_availability(conn: sqlite3.Connection, car_id: str,
                        start_date: str | None = None,
                        end_date: str | None = None) -> bool:
    car = get_car_by_id(conn, car_id)
    if car is None:
        return False
    if not car.available:
        return False
    if start_date and end_date:
        try:
            s = datetime.fromisoformat(start_date).date()
            e = datetime.fromisoformat(end_date).date()
            if e < s:
                return False
        except ValueError:
            pass
    return True


def get_car(conn: sqlite3.Connection, car_id: str) -> Car | None:
    return get_car_by_id(conn, car_id)


def compare_cars(conn: sqlite3.Connection, car_ids: list[str]) -> list[Car]:
    cars = []
    for cid in car_ids:
        c = get_car_by_id(conn, cid)
        if c:
            cars.append(c)
    return cars
