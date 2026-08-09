from app.mcp.payment.handler import submit_payment
from app.models.schemas import SessionState


def test_mock_payment_success():
    state = SessionState(session_id="pay-1")
    result = submit_payment(state, "UPI", 19500)
    assert result.status == "paid"
    assert result.transaction_id.startswith("MOCK-TXN-")


def test_mock_payment_failure_on_bad_method():
    state = SessionState(session_id="pay-2")
    result = submit_payment(state, "Crypto", 19500)
    assert result.status == "failed"


def test_no_raw_card_fields_in_payment_model():
    # PaymentInfo has no card_number/cvv fields at all — structurally impossible
    # to store real card data through this model.
    from app.models.schemas import PaymentInfo
    fields = set(PaymentInfo.model_fields.keys())
    assert "card_number" not in fields
    assert "cvv" not in fields
