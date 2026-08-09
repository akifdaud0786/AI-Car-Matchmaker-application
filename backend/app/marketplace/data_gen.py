"""Deterministic mock marketplace generator.

Produces 200 realistic car listings across 10 categories, with **at least 10
distinct brands represented in every single category** (not just 10 brands
overall) — this is what the hackathon brief actually asks for when a mock
marketplace is used: "at least 100 listings across at least 10 categories
and at least 10 brands per category." An earlier version of this generator
only guaranteed 10+ brands *in total*, which left several categories (e.g.
Electric, Hybrid, Sports) with as few as 4 brands — a disqualification risk.

Deterministic (seeded) so tests are stable and the dataset is reproducible.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

CATEGORIES = [
    "Hatchback", "Sedan", "SUV", "Luxury Sedan", "Luxury SUV",
    "Sports", "Electric", "Hybrid", "MPV", "Off-road",
]

# Every category below lists >=10 (brand, model) pairs. This is the single
# source of truth for both brand coverage and model naming — the generator
# no longer infers category from a global model->category guess, so a
# category's brand list can never silently shrink.
CATEGORY_BRAND_MODELS: dict[str, list[tuple[str, str]]] = {
    "Hatchback": [
        ("Maruti Suzuki", "Swift"), ("Maruti Suzuki", "Baleno"),
        ("Hyundai", "i20"), ("Hyundai", "Grand i10 Nios"),
        ("Tata", "Altroz"), ("Tata", "Tiago"),
        ("Honda", "Jazz"), ("Toyota", "Glanza"),
        ("Renault", "Kwid"), ("Nissan", "Micra"),
        ("Volkswagen", "Polo"), ("Skoda", "Fabia"),
        ("Citroen", "C3"),
    ],
    "Sedan": [
        ("Honda", "City"), ("Hyundai", "Verna"),
        ("Skoda", "Slavia"), ("Volkswagen", "Virtus"),
        ("Toyota", "Camry"), ("Maruti Suzuki", "Ciaz"),
        ("Tata", "Tigor"), ("MG", "5"),
        ("Citroen", "C-Elysee"), ("Nissan", "Sunny"),
        ("Kia", "K5"),
    ],
    "SUV": [
        ("Tata", "Nexon"), ("Hyundai", "Creta"),
        ("Kia", "Seltos"), ("Maruti Suzuki", "Brezza"),
        ("Mahindra", "XUV300"), ("Toyota", "Urban Cruiser"),
        ("Honda", "Elevate"), ("Renault", "Duster"),
        ("Nissan", "Magnite"), ("MG", "Astor"),
    ],
    "Luxury Sedan": [
        ("BMW", "3 Series"), ("BMW", "5 Series"),
        ("Mercedes-Benz", "C-Class"), ("Mercedes-Benz", "E-Class"),
        ("Audi", "A4"), ("Audi", "A6"),
        ("Volvo", "S60"), ("Lexus", "ES"),
        ("Jaguar", "XF"), ("Skoda", "Superb"),
        ("Genesis", "G70"), ("Cadillac", "CT5"),
        ("Infiniti", "Q50"),
    ],
    "Luxury SUV": [
        ("BMW", "X3"), ("BMW", "X5"),
        ("Mercedes-Benz", "GLE"), ("Mercedes-Benz", "GLA"),
        ("Audi", "Q5"), ("Audi", "Q7"),
        ("Volvo", "XC60"), ("Lexus", "RX"),
        ("Land Rover", "Range Rover Evoque"), ("Porsche", "Macan"),
        ("Jeep", "Grand Cherokee"), ("Genesis", "GV80"),
        ("Cadillac", "Escalade"),
    ],
    "Sports": [
        ("BMW", "M2"), ("Audi", "TT"),
        ("Mercedes-Benz", "AMG GT"), ("Porsche", "718 Cayman"),
        ("Porsche", "911"), ("Jaguar", "F-Type"),
        ("Ford", "Mustang"), ("Nissan", "GT-R"),
        ("Toyota", "GR Supra"), ("Mini", "John Cooper Works"),
        ("Volkswagen", "GTI"), ("Chevrolet", "Camaro"),
    ],
    "Electric": [
        ("Tata", "Nexon EV"), ("MG", "ZS EV"),
        ("Hyundai", "Ioniq 5"), ("Mahindra", "XUV400"),
        ("BYD", "Atto 3"), ("Citroen", "eC3"),
        ("Kia", "EV6"), ("BMW", "iX1"),
        ("Mercedes-Benz", "EQB"), ("Volvo", "XC40 Recharge"),
    ],
    "Hybrid": [
        ("Toyota", "Camry Hybrid"), ("Honda", "City Hybrid"),
        ("Hyundai", "Tucson Hybrid"), ("Kia", "Carens Hybrid"),
        ("Maruti Suzuki", "Grand Vitara Hybrid"), ("MG", "Astor Hybrid"),
        ("Volvo", "S90 Recharge"), ("Mercedes-Benz", "C300e"),
        ("BMW", "330e"), ("Lexus", "NX 350h"),
    ],
    "MPV": [
        ("Toyota", "Innova Crysta"), ("Maruti Suzuki", "Ertiga"),
        ("Kia", "Carens"), ("Renault", "Triber"),
        ("Mahindra", "Marazzo"), ("Honda", "Mobilio"),
        ("Nissan", "Evalia"), ("Volkswagen", "Multivan"),
        ("Citroen", "SpaceTourer"), ("Tata", "Winger"),
    ],
    "Off-road": [
        ("Mahindra", "Thar"), ("Mahindra", "Scorpio-N"),
        ("Toyota", "Fortuner"), ("Toyota", "Land Cruiser"),
        ("Jeep", "Wrangler"), ("Jeep", "Compass"),
        ("Land Rover", "Defender"), ("Ford", "Endeavour"),
        ("Isuzu", "MU-X"), ("Maruti Suzuki", "Jimny"),
        ("Tata", "Safari"), ("Skoda", "Kodiaq"),
        ("Nissan", "Terrano"),
    ],
}

# Sanity: every category must have >=10 distinct brands.
for _cat, _pairs in CATEGORY_BRAND_MODELS.items():
    _brands = {b for b, _ in _pairs}
    assert len(_brands) >= 10, f"{_cat} only has {len(_brands)} brands"

LOCATIONS = ["Delhi", "Mumbai", "Bengaluru", "Pune", "Hyderabad", "Chennai",
             "Kolkata", "Gurugram", "Noida", "Ahmedabad"]

FUEL_BY_CATEGORY = {
    "Electric": ["Electric"],
    "Hybrid": ["Hybrid"],
}
DEFAULT_FUELS = ["Petrol", "Diesel", "CNG"]

FEATURE_POOL = [
    "Sunroof", "ADAS", "Wireless CarPlay", "Leather Seats", "360 Camera",
    "Ventilated Seats", "Panoramic Roof", "Cruise Control", "Heads-up Display",
    "Wireless Charging", "Bose Sound System", "Air Purifier", "Rear Entertainment",
    "Auto-dimming Mirrors", "Powered Tailgate",
]

BASE_PRICE_BY_CATEGORY = {
    "Hatchback": 700_000,
    "Sedan": 1_200_000,
    "SUV": 1_600_000,
    "Luxury Sedan": 5_500_000,
    "Luxury SUV": 7_000_000,
    "Sports": 9_500_000,
    "Electric": 2_200_000,
    "Hybrid": 2_800_000,
    "MPV": 1_900_000,
    "Off-road": 3_200_000,
}


def _rental_price(purchase_price: float) -> float:
    # Calibrated so a ~₹65-70L Luxury SUV (e.g. BMW X3, per the brief's own
    # worked example) rents around ₹7,000/day: ~0.09-0.13% of purchase price.
    pct = random.uniform(0.0009, 0.0013)
    return round(purchase_price * pct, -2)  # round to nearest 100


# Deterministic (category-based, not per-listing-random) seat counts. This is
# the fix for a real data-integrity bug: seats used to be picked independently
# of category, which could produce a nonsense listing like "Tata Altroz
# (Hatchback), 7 seats". Body styles that are always 5-seaters in the
# mainstream Indian market are pinned; only genuinely variable-seat body
# styles (MPV, Off-road, Luxury SUV, Sports) roll among realistic options.
FIVE_SEATER_ONLY = {"Hatchback", "Sedan", "Luxury Sedan", "Electric", "Hybrid"}


def _seats_for_category(category: str) -> int:
    if category in FIVE_SEATER_ONLY:
        return 5
    if category == "SUV":
        return 5
    if category == "Luxury SUV":
        return random.choice([5, 5, 7])
    if category == "Sports":
        return random.choice([2, 2, 4])
    if category == "MPV":
        return random.choice([6, 7, 7, 8])
    if category == "Off-road":
        return random.choice([5, 7, 7])
    return 5


# Mileage (km/l) by fuel type, for every fuel except Electric (which reports
# range_km instead — mixing units on one field is how "8 km/l EV" bugs happen).
MILEAGE_RANGE_BY_FUEL = {
    "Petrol": (14.0, 19.5),
    "Diesel": (17.5, 23.5),
    "CNG": (23.0, 28.5),
    "Hybrid": (19.0, 27.0),
}
EV_RANGE_KM = (220.0, 550.0)

# Annual maintenance cost band (INR/year) by category — reflects real-world
# service/parts cost tiers (EVs cheapest to maintain, Sports/Luxury priciest).
MAINTENANCE_RANGE_BY_CATEGORY = {
    "Hatchback": (7_000, 14_000),
    "Sedan": (10_000, 18_000),
    "SUV": (14_000, 24_000),
    "Luxury Sedan": (55_000, 110_000),
    "Luxury SUV": (65_000, 130_000),
    "Sports": (85_000, 175_000),
    "Electric": (4_000, 11_000),
    "Hybrid": (14_000, 24_000),
    "MPV": (13_000, 21_000),
    "Off-road": (18_000, 32_000),
}


def _mileage_fields(category: str, fuel_type: str) -> dict:
    if fuel_type == "Electric":
        return {"mileage_kmpl": None, "range_km": round(random.uniform(*EV_RANGE_KM), -1)}
    lo, hi = MILEAGE_RANGE_BY_FUEL[fuel_type]
    return {"mileage_kmpl": round(random.uniform(lo, hi), 1), "range_km": None}


def _maintenance_cost(category: str) -> float:
    lo, hi = MAINTENANCE_RANGE_BY_CATEGORY[category]
    return round(random.uniform(lo, hi), -2)


def generate_cars(min_count: int = 200, seed: int = 42,
                   listings_per_brand: int = 2) -> list[dict]:
    """Generates listings category-by-category so brand coverage per
    category is guaranteed rather than emergent. Each (category, brand,
    model) combo gets `listings_per_brand` listings (different year/
    location/trim) — 10 categories x ~11 brands x 2 = ~200+ listings,
    comfortably clearing `min_count`."""
    random.seed(seed)
    cars: list[dict] = []
    counter = 1

    def make_car(category: str, brand: str, model: str) -> dict:
        nonlocal counter
        year = random.choice([2022, 2023, 2024, 2025, 2026])
        base = BASE_PRICE_BY_CATEGORY[category]
        purchase_price = round(base * random.uniform(0.85, 1.35), -3)
        fuels = FUEL_BY_CATEGORY.get(category, DEFAULT_FUELS)
        fuel_type = random.choice(fuels)
        transmission = random.choice(["Automatic", "Manual"]) if category not in (
            "Luxury Sedan", "Luxury SUV", "Sports", "Electric") else "Automatic"
        seats = _seats_for_category(category)
        rating = round(random.uniform(3.8, 5.0), 1)
        features = random.sample(FEATURE_POOL, k=random.randint(3, 6))
        car = {
            "id": f"CAR-{counter:03d}",
            "brand": brand,
            "model": model,
            "year": year,
            "category": category,
            "fuel_type": fuel_type,
            "transmission": transmission,
            "seats": seats,
            "location": random.choice(LOCATIONS),
            "purchase_price": purchase_price,
            "rental_price_per_day": _rental_price(purchase_price),
            "rating": rating,
            "features": features,
            "available": random.random() > 0.08,
            "maintenance_annual_cost": _maintenance_cost(category),
            **_mileage_fields(category, fuel_type),
        }
        counter += 1
        return car

    for category, pairs in CATEGORY_BRAND_MODELS.items():
        for brand, model in pairs:
            for _ in range(listings_per_brand):
                cars.append(make_car(category, brand, model))

    # Top up (round-robin over every category's pairs) until we clear the
    # requested minimum — keeps brand/category coverage identical, just adds
    # more trims/years/locations for a richer catalogue.
    all_pairs = [(cat, b, m) for cat, pairs in CATEGORY_BRAND_MODELS.items() for b, m in pairs]
    i = 0
    while len(cars) < min_count:
        cat, brand, model = all_pairs[i % len(all_pairs)]
        cars.append(make_car(cat, brand, model))
        i += 1

    return cars


def write_seed_file(path: Path, min_count: int = 200, seed: int = 42) -> list[dict]:
    cars = generate_cars(min_count=min_count, seed=seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cars, indent=2))
    return cars


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[3] / "data" / "cars.json"
    cars = write_seed_file(out)
    cats = {c["category"] for c in cars}
    brands = {c["brand"] for c in cars}
    from collections import defaultdict
    by_cat_brands: dict[str, set] = defaultdict(set)
    for c in cars:
        by_cat_brands[c["category"]].add(c["brand"])
    min_brands_per_cat = min(len(v) for v in by_cat_brands.values())
    print(f"Generated {len(cars)} cars, {len(cats)} categories, {len(brands)} brands total, "
          f"min {min_brands_per_cat} brands/category -> {out}")
