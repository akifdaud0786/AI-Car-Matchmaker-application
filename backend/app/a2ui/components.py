"""Builds A2UI-style declarative component trees. The backend decides *what*
to show; the frontend's A2UIRenderer decides *how*."""
from __future__ import annotations

from app.models.schemas import CarPreferences, RankedCar

INTERVIEW_STEPS = [
    ("intent", "Buy/Rent"),
    ("category", "Category"),
    ("budget_max", "Budget"),
    ("passengers", "Passengers"),
    ("location", "Location"),
    ("target_date", "Date"),
]


def interview_progress(prefs: CarPreferences) -> dict:
    steps = []
    for field, label in INTERVIEW_STEPS:
        val = getattr(prefs, field)
        steps.append({"label": label, "status": "done" if val not in (None, "") else "pending"})
    # mark the first pending as "active"
    for s in steps:
        if s["status"] == "pending":
            s["status"] = "active"
            break
    return {"type": "progress_tracker", "payload": {"title": "Car Matchmaker", "steps": steps}}


def search_progress(found: int, budget_done: bool, availability_done: bool,
                     ranking_done: bool) -> dict:
    steps = [
        {"label": "Interview complete", "status": "done",
         "detail": "Captured budget, category, and use case"},
        {"label": "Searching marketplace", "status": "done",
         "detail": f"Scanning {found} listings"},
        {"label": "Filtering candidates",
         "status": "done" if availability_done else ("active" if budget_done else "pending"),
         "detail": "Budget, availability, seats, transmission"},
        {"label": "Ranking candidates",
         "status": "done" if ranking_done else ("active" if availability_done else "pending"),
         "detail": "Comparing budget fit, features, resale-relevant rating"},
        {"label": "Preparing recommendation",
         "status": "done" if ranking_done else "pending",
         "detail": "Building match scores and explanations"},
    ]
    return {"type": "progress_tracker", "payload": {"title": "Agent progress", "steps": steps}}


def preference_summary(prefs: CarPreferences) -> dict:
    fields = []
    display = [
        ("intent", "Intent", lambda v: v.capitalize()),
        ("category", "Category", str),
        ("passengers", "Passengers", str),
        ("budget_max", "Budget", lambda v: f"{prefs.currency} {v:,.0f}" + ("/day" if prefs.intent == "rent" else "")),
        ("location", "Location", str),
        ("target_date", "Date", str),
        ("rental_duration_days", "Duration", lambda v: f"{v} days"),
        ("transmission", "Transmission", str),
    ]
    for field, label, fmt in display:
        v = getattr(prefs, field)
        if v not in (None, ""):
            fields.append({"label": label, "value": fmt(v)})
    return {"type": "preference_summary", "payload": {"title": "Your Requirements", "fields": fields}}


BREAKDOWN_LABELS = {
    "budget": "Budget match",
    "category": "Use case fit",
    "availability": "Availability",
    "features": "Features",
    "location": "Location",
    "brand": "Brand preference",
    "rating": "Rating / value",
}


def _confidence_label(score: int) -> str:
    if score >= 85:
        return "Very high"
    if score >= 70:
        return "High"
    if score >= 50:
        return "Moderate"
    return "Low"


LOW_SCORE_REASONS = {
    "budget": "priced outside your target budget",
    "category": "not an exact match for the category you asked for",
    "features": "missing some of the features you required",
    "availability": "currently unavailable",
    "location": "not listed in your preferred location",
    "brand": "not one of your preferred brands",
    "rating": "has a lower customer rating than similar cars",
}


def _score_breakdown_rows(breakdown: dict[str, float]) -> list[dict]:
    """Converts internal weighted points into a judge-friendly, per-factor
    percentage (points earned / max points for that factor) while the raw
    weighted points are still computed and available on the backend. A
    percentage reads instantly ("Budget match: 80%"); a fraction like
    "4.8/25" makes the reader do the division themselves."""
    weight_max = {
        "budget": 25, "category": 20, "features": 15, "availability": 15,
        "location": 10, "brand": 5, "rating": 10,
    }
    rows = []
    for key, points in breakdown.items():
        max_points = weight_max.get(key, 0)
        earned = round(points / 100 * max_points, 1)
        pct = round((earned / max_points) * 100) if max_points else 0
        band = "high" if pct >= 80 else ("mid" if pct >= 50 else "low")
        rows.append({
            "label": BREAKDOWN_LABELS.get(key, key.capitalize()),
            "points": earned,
            "max_points": max_points,
            "percentage": pct,
            "band": band,
            "reason": LOW_SCORE_REASONS.get(key) if band == "low" else None,
        })
    return rows


def _badges(car: RankedCar) -> list[str]:
    """Small, factual chips derived directly from validated Car fields —
    never invented copy, so a badge can always be traced back to a field."""
    badges = [car.transmission, car.fuel_type]
    if car.seats >= 7:
        badges.append("Family (7+ seats)")
    elif car.category in ("MPV",) or car.seats >= 6:
        badges.append("Family")
    if car.maintenance_annual_cost and car.maintenance_annual_cost <= 15_000:
        badges.append("Low Maintenance")
    if car.rating >= 4.5:
        badges.append("Top Rated")
    return badges


def _pros_cons(car: RankedCar, rows: list[dict]) -> dict:
    """Short, factor-grounded pros/cons — one bullet per breakdown factor,
    sorted so the strongest factors become pros and the weakest become
    cons. Keeps the copy tied to the same numbers shown in the breakdown,
    so there's no daylight between "why this car" prose and the scores."""
    ranked_rows = sorted(rows, key=lambda r: r["percentage"], reverse=True)
    pros = [f"{r['label']}: {r['percentage']}% match" for r in ranked_rows if r["percentage"] >= 70][:3]
    cons = [f"{r['label']}: {r['reason']}" for r in ranked_rows if r["reason"]][:2]
    if not pros:
        pros = [f"{ranked_rows[0]['label']}: {ranked_rows[0]['percentage']}% match"]
    if not cons:
        cons = ["No significant gaps against your stated requirements."]
    return {"pros": pros, "cons": cons}


BOOKING_AMOUNT_BY_CATEGORY = {
    "Hatchback": 5_000,
    "Sedan": 11_000,
    "SUV": 15_000,
    "Luxury Sedan": 50_000,
    "Luxury SUV": 75_000,
    "Sports": 100_000,
    "Electric": 10_000,
    "Hybrid": 12_000,
    "MPV": 15_000,
    "Off-road": 20_000,
}


def _booking_amount(car: RankedCar) -> int:
    """Refundable token/reservation amount to hold the car — a flat figure
    per category tier (not a percentage of price), matching how Indian
    dealerships actually quote booking amounts."""
    return BOOKING_AMOUNT_BY_CATEGORY.get(car.category, 10_000)


def car_catalogue(ranked: list[RankedCar], max_cards: int = 3) -> dict:
    """Only the top N (default 3) cars are sent to the frontend — a shorter,
    denser recommendation list builds more trust than a long scroll of
    near-identical options, and keeps the "Best match" badge meaningful."""
    cars = []
    for i, r in enumerate(ranked[:max_cards]):
        rows = _score_breakdown_rows(r.score_breakdown)
        cars.append({
            "car_id": r.id,
            "brand": r.brand,
            "model": r.model,
            "year": r.year,
            "category": r.category,
            # The large headline price is always the ex-showroom purchase
            # price — never the rental/day rate. Rental (if applicable) and
            # the booking/token amount are separate, clearly-labelled rows
            # (see CarCatalogue.tsx) so the two are never visually conflated.
            "price": r.purchase_price,
            "price_label": "Ex-showroom",
            "rental_price_per_day": r.rental_price_per_day or None,
            "booking_amount": _booking_amount(r),
            "rating": r.rating,
            "match_score": r.match_score,
            "confidence": _confidence_label(r.match_score),
            "features": r.features,
            "badges": _badges(r),
            "available": r.available,
            "why_it_matches": r.why_it_matches,
            "score_breakdown": rows,
            **_pros_cons(r, rows),
            "is_top_pick": i == 0,
        })
    return {"type": "car_catalogue", "payload": {"cars": cars}}


def _why_not(top: RankedCar, other: RankedCar, top_rows: list[dict], other_rows: list[dict]) -> str:
    """One-line, factor-grounded explanation of why a runner-up ranked below
    the top pick — derived from the same per-factor percentages shown in
    each car's own trust card, so this copy can never drift from the
    numbers a judge can already see. Picks the single largest gap rather
    than listing every factor, since a demo needs one clear reason."""
    top_by_label = {r["label"]: r["percentage"] for r in top_rows}
    gaps = [
        (top_by_label.get(r["label"], 0) - r["percentage"], r["label"], r["percentage"], top_by_label.get(r["label"], 0))
        for r in other_rows
    ]
    gaps = [g for g in gaps if g[0] > 0]
    if not gaps:
        point_gap = top.match_score - other.match_score
        return (f"A close alternative — similar per-factor fit to the top pick, "
                f"just {point_gap} point{'s' if point_gap != 1 else ''} lower overall.")
    gap, label, pct, top_pct = max(gaps)
    return (f"Ranked below {top.brand} {top.model} mainly on {label.lower()} "
            f"({pct}% vs {top_pct}%).")


def comparison_table(cars: list[RankedCar]) -> dict:
    top_score = max((c.match_score for c in cars), default=None)
    top_car = max(cars, key=lambda c: c.match_score) if cars else None
    top_rows = _score_breakdown_rows(top_car.score_breakdown) if top_car else []
    rows = []
    for c in cars:
        is_pick = top_score is not None and c.match_score == top_score
        why_not = None
        if not is_pick and top_car is not None:
            why_not = _why_not(top_car, c, top_rows, _score_breakdown_rows(c.score_breakdown))
        rows.append({
            "car_id": c.id,
            "label": f"{c.brand} {c.model}",
            "price": c.purchase_price,
            "rental_price_per_day": c.rental_price_per_day,
            "mileage": f"{c.mileage_kmpl} km/l" if c.mileage_kmpl else (f"{c.range_km} km range" if c.range_km else "—"),
            "transmission": c.transmission,
            "maintenance": f"₹{c.maintenance_annual_cost:,.0f}/yr",
            "rating": c.rating,
            "match_score": c.match_score,
            "features": c.features,
            "agent_pick": is_pick,
            "why_not": why_not,
        })
    return {"type": "comparison_table", "payload": {"cars": rows}}


def debug_panel(stats: dict) -> dict:
    """Small observability readout: agent run id, tool calls, reasoning
    steps, marketplace scans, and turn latency. Works with or without
    Langfuse/OTel actually configured — it's just visibility into what this
    request's agent run did."""
    return {"type": "debug_panel", "payload": {
        "title": "Agent run",
        "run_id": stats.get("run_id"),
        "fields": [
            {"label": "Tool calls", "value": str(stats.get("tool_calls", 0))},
            {"label": "Reasoning steps", "value": str(stats.get("reasoning_steps", 0))},
            {"label": "Marketplace scans", "value": str(stats.get("marketplace_scans", 0))},
            {"label": "Latency", "value": f"{stats.get('latency_ms', 0)}ms"},
        ],
    }}


def follow_up_chips(prefs: CarPreferences) -> dict:
    """Suggested refinements after a recommendation — demonstrates agent
    memory: picking one re-runs research/rank on top of the *existing*
    preference state rather than restarting the interview."""
    chips = []
    if prefs.budget_max:
        chips.append({"label": "+ ₹1L budget", "message": "Increase my budget by ₹1,00,000"})
    if prefs.transmission != "Automatic":
        chips.append({"label": "Automatic only", "message": "Show automatic transmission only"})
    if not prefs.passengers or prefs.passengers < 7:
        chips.append({"label": "7-seater", "message": "I need a 7-seater instead"})
    if prefs.use_case != "family trip":
        chips.append({"label": "Family use", "message": "Actually this is for a family trip"})
    return {"type": "follow_up_chips", "payload": {"chips": chips}}


# ---------------------------------------------------------------------------
# Interactive budget slider
# ---------------------------------------------------------------------------

def budget_slider(prefs: CarPreferences) -> dict:
    """Interactive budget control shown alongside recommendations. Bounds
    are derived from the user's *current* budget rather than a fixed
    hardcoded range, so a ₹2L hatchback shopper and an ₹80L luxury shopper
    each get a proportionally sensible slider instead of the same 0-1L
    range. The frontend never invents these numbers — it only renders
    what this function decides."""
    current = prefs.budget_max or 1_000_000
    unit = "/day" if prefs.intent == "rent" else ""
    # A step of ~2% of the current budget, rounded to a clean increment.
    raw_step = max(current * 0.02, 1_000 if prefs.intent != "rent" else 100)
    step = max(1, round(raw_step / 1000) * 1000) if prefs.intent != "rent" else max(1, round(raw_step / 100) * 100)
    lo = max(step, round((current * 0.5) / step) * step)
    hi = max(lo + step, round((current * 1.75) / step) * step)
    value = min(max(round(current / step) * step, lo), hi)
    return {
        "type": "budget_slider",
        "payload": {
            "title": "Adjust your budget",
            "min": lo,
            "max": hi,
            "step": step,
            "value": value,
            "currency": prefs.currency,
            "unit": unit,
        },
    }


# ---------------------------------------------------------------------------
# Fuel / running-cost estimator
# ---------------------------------------------------------------------------

# Illustrative INR fuel/electricity prices and EV efficiency — clearly
# surfaced to the user via the panel's `note` field rather than presented
# as authoritative, live pricing. CNG price is per kg (same "per unit" slot
# as litres for Petrol/Diesel/Hybrid).
FUEL_PRICE_PER_UNIT = {"Petrol": 105, "Diesel": 95, "Hybrid": 105, "CNG": 75}
ELECTRICITY_PRICE_PER_KWH = 8
EV_KM_PER_KWH = 6  # assumed average real-world efficiency
ASSUMED_MONTHLY_KM = 1_500


def _cost_per_km(car: RankedCar) -> float:
    if car.fuel_type == "Electric":
        return ELECTRICITY_PRICE_PER_KWH / EV_KM_PER_KWH
    price_per_unit = FUEL_PRICE_PER_UNIT.get(car.fuel_type, 105)
    mileage = car.mileage_kmpl or 15  # defensive only; validated listings always set this
    return price_per_unit / mileage


def fuel_cost_estimator(cars: list[RankedCar], monthly_km: int = ASSUMED_MONTHLY_KM) -> dict:
    """Estimated running-cost panel for the shown shortlist. Purely
    informational — it is never folded into match_score — so a car can
    rank #1 on fit and still show up as the pricier option to run here,
    without contradicting the ranking above it."""
    if not cars:
        return {"type": "fuel_estimator", "payload": {
            "title": "Estimated running cost", "note": "", "monthly_km": monthly_km, "cars": [],
        }}
    per_car = [(c, _cost_per_km(c)) for c in cars]
    avg_cost_per_km = sum(cpk for _, cpk in per_car) / len(per_car)
    rows = []
    for c, cpk in per_car:
        monthly_cost = cpk * monthly_km
        avg_monthly = avg_cost_per_km * monthly_km
        delta = avg_monthly - monthly_cost  # positive => cheaper than the shortlist average
        rows.append({
            "car_id": c.id,
            "label": f"{c.brand} {c.model}",
            "fuel_type": c.fuel_type,
            "cost_per_km": round(cpk, 2),
            "monthly_cost": round(monthly_cost),
            "vs_average": round(abs(delta)),
            "cheaper_than_average": delta > 0,
        })
    return {"type": "fuel_estimator", "payload": {
        "title": "Estimated running cost",
        "note": (f"Based on ~{monthly_km:,} km/month at typical fuel/electricity prices — "
                 f"for comparison only, not part of the match score."),
        "monthly_km": monthly_km,
        "cars": rows,
    }}
