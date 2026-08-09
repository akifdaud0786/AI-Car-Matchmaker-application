"""Transparent weighted ranking, per the hackathon brief's scoring table."""
from __future__ import annotations

from app.models.schemas import Car, CarPreferences, RankedCar

WEIGHTS = {
    "budget": 0.25,
    "category": 0.20,
    "features": 0.15,
    "availability": 0.15,
    "location": 0.10,
    "brand": 0.05,
    "rating": 0.10,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def _score_budget(car: Car, prefs: CarPreferences) -> float:
    if not prefs.budget_max:
        return 0.7
    price = car.rental_price_per_day if prefs.intent == "rent" else car.purchase_price
    if price <= prefs.budget_max:
        # cheaper-but-close is rewarded slightly less than "just under budget"
        ratio = price / prefs.budget_max
        return min(1.0, 0.6 + 0.4 * ratio)
    over = (price - prefs.budget_max) / prefs.budget_max
    return max(0.0, 1.0 - over * 2)


def _score_category(car: Car, prefs: CarPreferences) -> float:
    if not prefs.category:
        return 0.5
    return 1.0 if car.category.lower() == prefs.category.lower() else 0.2


def _score_features(car: Car, prefs: CarPreferences) -> float:
    if not prefs.required_features:
        return 0.7
    have = {f.lower() for f in car.features}
    want = {f.lower() for f in prefs.required_features}
    if not want:
        return 0.7
    return len(have & want) / len(want)


def _score_availability(car: Car) -> float:
    return 1.0 if car.available else 0.0


def _score_location(car: Car, prefs: CarPreferences) -> float:
    if not prefs.location:
        return 0.5
    return 1.0 if car.location.lower() == prefs.location.lower() else 0.3


def _score_brand(car: Car, prefs: CarPreferences) -> float:
    if not prefs.preferred_brands:
        return 0.5
    return 1.0 if car.brand.lower() in {b.lower() for b in prefs.preferred_brands} else 0.2


def _score_rating(car: Car) -> float:
    return car.rating / 5.0


def score_car(car: Car, prefs: CarPreferences) -> tuple[int, dict[str, float]]:
    breakdown = {
        "budget": _score_budget(car, prefs) * WEIGHTS["budget"],
        "category": _score_category(car, prefs) * WEIGHTS["category"],
        "features": _score_features(car, prefs) * WEIGHTS["features"],
        "availability": _score_availability(car) * WEIGHTS["availability"],
        "location": _score_location(car, prefs) * WEIGHTS["location"],
        "brand": _score_brand(car, prefs) * WEIGHTS["brand"],
        "rating": _score_rating(car) * WEIGHTS["rating"],
    }
    total = round(sum(breakdown.values()) * 100)
    return total, {k: round(v * 100, 1) for k, v in breakdown.items()}


def explain(car: Car, prefs: CarPreferences, score: int) -> str:
    bits = []
    if prefs.budget_max:
        price = car.rental_price_per_day if prefs.intent == "rent" else car.purchase_price
        unit = "/day" if prefs.intent == "rent" else ""
        if price <= prefs.budget_max:
            bits.append(f"fits your {prefs.currency} {prefs.budget_max:,.0f}{unit} budget "
                        f"(priced at {prefs.currency} {price:,.0f}{unit})")
        else:
            over_pct = round((price / prefs.budget_max - 1) * 100)
            bits.append(f"is priced at {prefs.currency} {price:,.0f}{unit}, "
                        f"about {over_pct}% over your {prefs.currency} {prefs.budget_max:,.0f}{unit} budget")
    if prefs.passengers:
        bits.append(f"supports {car.seats} passengers")
    if prefs.location:
        if car.location.lower() == prefs.location.lower():
            bits.append(f"is available in {car.location}")
        else:
            bits.append(f"is listed in {car.location} rather than {prefs.location}")
    if prefs.transmission:
        bits.append(f"matches your preference for {car.transmission.lower()} transmission")
    detail = ", ".join(bits) if bits else "matches your overall requirements well"
    return f"{car.brand} {car.model} — {score}% match. {detail.capitalize()}."


def rank_cars(cars: list[Car], prefs: CarPreferences, top_n: int = 5) -> list[RankedCar]:
    scored = []
    for car in cars:
        score, breakdown = score_car(car, prefs)
        ranked = RankedCar(
            **car.model_dump(),
            match_score=score,
            why_it_matches=explain(car, prefs, score),
            score_breakdown=breakdown,
        )
        scored.append(ranked)
    scored.sort(key=lambda c: c.match_score, reverse=True)
    return scored[:top_n]
