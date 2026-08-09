def test_health(api_client):
    r = api_client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_chat_creates_session_and_replies(api_client):
    r = api_client.post("/api/chat", json={"message": "I want to rent an SUV"})
    assert r.status_code == 200
    data = r.json()
    assert data["session_id"]
    assert data["reply"]


def test_chat_full_demo_flow_reaches_recommend(api_client):
    r1 = api_client.post("/api/chat", json={"message": (
        "I want to rent a premium SUV for a family trip in Delhi. We are 5 "
        "people. My budget is 7000 per day. I need it from August 20 to "
        "August 23. Automatic transmission is preferred.")})
    data = r1.json()
    assert data["stage"] == "recommend"
    session_id = data["session_id"]

    r2 = api_client.get(f"/api/session/{session_id}")
    assert r2.status_code == 200
    assert r2.json()["ranked_results"]


def test_search_endpoint(api_client):
    r = api_client.post("/api/search", json={"preferences": {"category": "SUV"}})
    assert r.status_code == 200
    assert r.json()["count"] > 0


def test_booking_and_payment_endpoints_full_flow(api_client):
    r1 = api_client.post("/api/chat", json={"message": (
        "I want to rent an SUV in Delhi for 5 people, budget 7000 per day, "
        "from August 20 for 3 days, automatic.")})
    data = r1.json()
    session_id = data["session_id"]
    cat_block = next(b for b in data["ui_blocks"] if b["type"] == "car_catalogue")
    car_id = cat_block["payload"]["cars"][0]["car_id"]



    r2 = api_client.post("/api/select-car", json={"session_id": session_id, "car_id": car_id})
    assert r2.json()["stage"] == "book"

    r3 = api_client.post("/api/booking", json={"session_id": session_id, "form": {
        "name": "Asha Rao", "email": "asha@example.com", "phone": "9876543210",
        "pickup_location": "Delhi", "pickup_date": "2026-08-20", "return_date": "2026-08-23",
    }})
    assert r3.json()["stage"] == "pay"

    r4 = api_client.post("/api/payment/mock", json={
        "session_id": session_id, "method": "UPI", "amount": 21000,
    })
    body = r4.json()
    assert body["stage"] == "confirm"
    assert body["payment_status"] == "paid"
    assert body["transaction_id"].startswith("MOCK-TXN-")


def test_refine_budget_endpoint_reranks_with_new_budget(api_client):
    r1 = api_client.post("/api/chat", json={"message": (
        "I want to buy a hatchback for a family trip in Mumbai. We are 5 "
        "people. My budget is \u20b98,00,000. I need it from tomorrow.")})
    data = r1.json()
    assert data["stage"] == "recommend"
    session_id = data["session_id"]

    r2 = api_client.post("/api/refine-budget", json={"session_id": session_id, "budget_max": 1_500_000})
    assert r2.status_code == 200
    refined = r2.json()
    assert refined["stage"] == "recommend"
    block_types = {b["type"] for b in refined["ui_blocks"]}
    assert "car_catalogue" in block_types
    assert "budget_slider" in block_types
    assert "fuel_estimator" in block_types

    r3 = api_client.get(f"/api/session/{session_id}")
    assert r3.json()["preferences"]["budget_max"] == 1_500_000


def test_refine_budget_before_recommendations_is_rejected(api_client):
    r1 = api_client.post("/api/chat", json={"message": "hi"})
    session_id = r1.json()["session_id"]
    r2 = api_client.post("/api/refine-budget", json={"session_id": session_id, "budget_max": 500_000})
    assert r2.status_code == 200
    assert r2.json()["ui_blocks"] == []


def test_refine_budget_rejects_non_positive_amount(api_client):
    r1 = api_client.post("/api/chat", json={"message": (
        "I want to buy a hatchback for a family trip in Mumbai. We are 5 "
        "people. My budget is \u20b98,00,000. I need it from tomorrow.")})
    session_id = r1.json()["session_id"]
    r2 = api_client.post("/api/refine-budget", json={"session_id": session_id, "budget_max": -100})
    assert r2.status_code == 200
    assert "positive" in r2.json()["reply"].lower()


def test_refine_budget_missing_session_404s(api_client):
    r = api_client.post("/api/refine-budget", json={"session_id": "does-not-exist", "budget_max": 500_000})
    assert r.status_code == 404
