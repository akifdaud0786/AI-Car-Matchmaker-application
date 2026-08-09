"""Data-quality regression tests. These guard against the exact class of bug
this hackathon brief called out — e.g. a Tata Altroz (Hatchback) generated
with 7 seats — by validating every listing against the strict `Car` schema
and asserting explicit factual-consistency rules."""
import json

import pytest
from pydantic import ValidationError

from app.marketplace.data_gen import generate_cars
from app.models.schemas import Car, FIVE_SEATER_ONLY_CATEGORIES, FUEL_TYPES, TRANSMISSIONS, VALID_SEATS


@pytest.fixture()
def cars() -> list[dict]:
    return generate_cars(min_count=200, seed=42)


def test_every_listing_passes_schema_validation(cars):
    """Every generated listing must satisfy all Car field validators
    (seat range, fuel type, transmission, mileage/range bounds, price
    bounds) — not just "looks roughly right"."""
    errors = []
    for c in cars:
        try:
            Car(**c)
        except ValidationError as e:
            errors.append((c.get("id"), str(e)))
    assert not errors, f"{len(errors)} listings failed validation: {errors[:5]}"


def test_tata_altroz_is_a_five_seater(cars):
    """Explicit regression test for the exact example named in the brief."""
    altroz_listings = [c for c in cars if c["brand"] == "Tata" and c["model"] == "Altroz"]
    assert altroz_listings, "expected at least one Tata Altroz listing in the dataset"
    for c in altroz_listings:
        assert c["seats"] == 5, f"Tata Altroz must be a 5-seater, got {c['seats']}"


def test_hatchback_sedan_luxury_sedan_are_always_five_seaters(cars):
    for c in cars:
        if c["category"] in FIVE_SEATER_ONLY_CATEGORIES:
            assert c["seats"] == 5, (
                f"{c['brand']} {c['model']} is a {c['category']} with {c['seats']} seats"
            )


def test_seats_are_within_realistic_bounds(cars):
    for c in cars:
        assert c["seats"] in VALID_SEATS, f"{c['id']} has unrealistic seat count {c['seats']}"


def test_fuel_type_and_transmission_are_known_values(cars):
    for c in cars:
        assert c["fuel_type"] in FUEL_TYPES, f"{c['id']} has unknown fuel_type {c['fuel_type']!r}"
        assert c["transmission"] in TRANSMISSIONS, f"{c['id']} has unknown transmission {c['transmission']!r}"


def test_electric_cars_report_range_not_mileage(cars):
    for c in cars:
        if c["fuel_type"] == "Electric":
            assert c.get("mileage_kmpl") is None, f"{c['id']} is Electric but has mileage_kmpl set"
            assert c.get("range_km") is not None and 80 <= c["range_km"] <= 700, (
                f"{c['id']} is Electric but has an unrealistic/missing range_km"
            )
        else:
            assert c.get("mileage_kmpl") is not None and 5 <= c["mileage_kmpl"] <= 35, (
                f"{c['id']} ({c['fuel_type']}) has an unrealistic/missing mileage_kmpl"
            )


def test_prices_are_within_realistic_ranges(cars):
    for c in cars:
        assert 150_000 <= c["purchase_price"] <= 25_000_000, f"{c['id']} purchase_price out of range"
        assert c["rental_price_per_day"] > 0, f"{c['id']} rental_price_per_day must be positive"


def test_maintenance_cost_is_positive(cars):
    for c in cars:
        assert c["maintenance_annual_cost"] > 0, f"{c['id']} missing maintenance_annual_cost"


def test_seed_json_on_disk_matches_schema():
    """Catches drift between the checked-in data/cars.json and the current
    schema (e.g. if the generator changes but the seed file isn't regenerated)."""
    from pathlib import Path
    seed_path = Path(__file__).resolve().parents[2] / "data" / "cars.json"
    on_disk = json.loads(seed_path.read_text())
    assert len(on_disk) >= 200
    for c in on_disk:
        Car(**c)  # raises if invalid
