from app.agents import interview
from app.agents.orchestrator import CarMatchmakerAgent
from app.models.schemas import CarPreferences, SessionState


def test_asks_one_missing_question_at_a_time():
    prefs = CarPreferences()
    q1 = interview.next_missing_question(prefs)
    assert q1 is not None
    assert isinstance(q1, str)


def test_does_not_reask_answered_fields():
    prefs = CarPreferences(intent="rent")
    q = interview.next_missing_question(prefs)
    assert "buy or rent" not in (q or "").lower()


def test_orchestrator_full_demo_flow(conn):
    agent = CarMatchmakerAgent(conn)
    state = SessionState(session_id="demo")

    msg = ("I want to rent a premium SUV for a family trip in Delhi. We are 5 "
           "people. My budget is 7000 per day. I need it from August 20 to "
           "August 23. Automatic transmission is preferred.")
    resp = agent.handle_message(state, msg)

    assert state.preferences.intent == "rent"
    assert state.preferences.passengers == 5
    assert state.stage in ("recommend", "interview")
    # Should have moved past interview since all required fields were given
    assert state.preferences.is_complete()
    assert len(state.ranked_results) > 0
    assert resp.ui_blocks


def test_orchestrator_asks_followups_when_incomplete(conn):
    agent = CarMatchmakerAgent(conn)
    state = SessionState(session_id="demo2")
    resp = agent.handle_message(state, "I need an SUV for my family trip.")
    assert state.stage == "interview"
    assert resp.reply  # should ask a follow-up, not crash


def test_select_car_moves_to_book_stage(conn):
    agent = CarMatchmakerAgent(conn)
    state = SessionState(session_id="demo3")
    agent.handle_message(state, "I want to rent an SUV in Delhi for 5 people, budget "
                                 "7000 per day, from August 20 for 3 days, automatic.")
    assert state.ranked_results
    car_id = state.ranked_results[0].id
    resp = agent.select_car(state, car_id)
    assert state.stage == "book"
    assert resp.mcp_app is not None
    assert resp.mcp_app.get("mcp_app") == "booking_form"
