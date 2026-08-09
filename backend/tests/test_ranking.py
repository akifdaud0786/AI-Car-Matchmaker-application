from app.agents import ranking
from app.marketplace.db import all_cars
from app.models.schemas import CarPreferences


def test_weights_sum_to_one():
    assert abs(sum(ranking.WEIGHTS.values()) - 1.0) < 1e-9


def test_rank_cars_returns_top_5_sorted(conn):
    cars = all_cars(conn)
    prefs = CarPreferences(intent="rent", category="SUV", budget_max=8000,
                            passengers=5, location="Delhi", transmission="Automatic")
    ranked = ranking.rank_cars(cars, prefs, top_n=5)
    assert len(ranked) <= 5
    scores = [c.match_score for c in ranked]
    assert scores == sorted(scores, reverse=True)


def test_every_recommendation_has_explanation(conn):
    cars = all_cars(conn)
    prefs = CarPreferences(intent="buy", category="Sedan", budget_max=1_500_000)
    ranked = ranking.rank_cars(cars, prefs, top_n=5)
    for car in ranked:
        assert car.why_it_matches
        assert "%" in car.why_it_matches


def test_score_is_0_to_100(conn):
    cars = all_cars(conn)
    prefs = CarPreferences(intent="rent", budget_max=5000)
    for car in cars[:20]:
        score, breakdown = ranking.score_car(car, prefs)
        assert 0 <= score <= 100
