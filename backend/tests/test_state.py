from app.agents import interview
from app.models.schemas import CarPreferences, SessionState


def test_preferences_start_empty():
    prefs = CarPreferences()
    assert not prefs.is_complete()
    assert "intent" in prefs.missing_required_fields()


def test_extraction_never_erases_filled_fields():
    prefs = CarPreferences(intent="rent", category="SUV")
    updated = interview.extract_preferences("actually I want a hatchback", prefs)
    # deterministic extractor only fills None fields; category stays SUV
    assert updated.intent == "rent"
    assert updated.category == "SUV"


def test_full_demo_message_fills_most_fields():
    prefs = CarPreferences()
    msg = ("I want to rent a premium SUV for a family trip in Delhi. We are 5 "
           "people. My budget is 7000 per day. I need it from August 20 to "
           "August 23. Automatic transmission is preferred.")
    updated = interview.extract_preferences(msg, prefs)
    assert updated.intent == "rent"
    assert updated.category == "Luxury SUV"
    assert updated.passengers == 5
    assert updated.location == "Delhi"
    assert updated.budget_max == 7000
    assert updated.transmission == "Automatic"
    assert updated.target_date == "August 20"


def test_stage_transitions_are_typed():
    state = SessionState(session_id="s1")
    assert state.stage == "interview"
    state.stage = "book"
    assert state.stage == "book"


def test_session_roundtrip_json():
    state = SessionState(session_id="abc", preferences=CarPreferences(intent="buy"))
    dumped = state.model_dump_json()
    restored = SessionState.model_validate_json(dumped)
    assert restored.session_id == "abc"
    assert restored.preferences.intent == "buy"
