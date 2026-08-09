from app.marketplace.data_gen import generate_cars
from app.marketplace.db import all_cars, get_car_by_id
from app.models.schemas import CarPreferences
from app.tools import marketplace_tools as tools


def test_generates_at_least_150_listings():
    cars = generate_cars(min_count=150)
    assert len(cars) >= 150


def test_at_least_10_categories_and_brands():
    cars = generate_cars(min_count=150)
    categories = {c["category"] for c in cars}
    brands = {c["brand"] for c in cars}
    assert len(categories) >= 10
    assert len(brands) >= 10


def test_at_least_10_brands_per_category():
    """The brief requires >=10 brands *within each* category, not just 10
    brands overall — a dataset with 10 categories but brand diversity
    concentrated in only a couple of them would technically clear the old,
    weaker assertion above while still failing the actual requirement."""
    cars = generate_cars(min_count=150)
    by_category: dict[str, set[str]] = {}
    for c in cars:
        by_category.setdefault(c["category"], set()).add(c["brand"])
    assert len(by_category) >= 10
    for category, brands in by_category.items():
        assert len(brands) >= 10, f"{category} only has {len(brands)} brands: {sorted(brands)}"


def test_db_seed_and_lookup(conn):
    cars = all_cars(conn)
    assert len(cars) >= 150
    first = cars[0]
    fetched = get_car_by_id(conn, first.id)
    assert fetched is not None
    assert fetched.id == first.id


def test_search_cars_by_category_and_location(conn):
    prefs = CarPreferences(category="SUV", location="Delhi")
    results = tools.search_cars(conn, prefs)
    assert len(results) > 0


def test_filter_cars_respects_budget(conn):
    cars = all_cars(conn)
    prefs = CarPreferences(intent="rent", budget_max=3000)
    filtered = tools.filter_cars(cars, prefs)
    cheap_enough = [c for c in filtered if c.rental_price_per_day <= 3300]
    assert len(cheap_enough) == len(filtered)


def test_check_availability(conn):
    cars = all_cars(conn)
    available_car = next(c for c in cars if c.available)
    assert tools.check_availability(conn, available_car.id) is True
    assert tools.check_availability(conn, "NOT-REAL") is False


def test_compare_cars(conn):
    cars = all_cars(conn)[:3]
    ids = [c.id for c in cars]
    compared = tools.compare_cars(conn, ids)
    assert len(compared) == 3
