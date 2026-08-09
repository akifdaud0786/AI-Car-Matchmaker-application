"""Core Pydantic models shared across the app."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Marketplace
# ---------------------------------------------------------------------------

FUEL_TYPES = {"Petrol", "Diesel", "CNG", "Electric", "Hybrid"}
TRANSMISSIONS = {"Automatic", "Manual"}
VALID_SEATS = {2, 4, 5, 6, 7, 8}
# Body styles that are factually always 5-seaters (no 2/4/6/7/8-seat trims
# exist in the mainstream Indian market for these categories). Used to catch
# data-generation bugs like "Tata Altroz, 7 seats" before they ever reach a
# judge's screen.
FIVE_SEATER_ONLY_CATEGORIES = {"Hatchback", "Sedan", "Luxury Sedan"}


class Car(BaseModel):
    id: str
    brand: str
    model: str
    year: int
    category: str
    fuel_type: str
    transmission: str
    seats: int
    location: str
    purchase_price: float
    rental_price_per_day: float
    rating: float
    features: list[str] = Field(default_factory=list)
    available: bool = True
    # Trust / data-quality fields (goal: judges can sanity-check the data).
    mileage_kmpl: Optional[float] = None   # km/l — Petrol/Diesel/CNG/Hybrid only
    range_km: Optional[float] = None       # km per full charge — Electric only
    maintenance_annual_cost: float = 0.0   # INR/year, used to derive the "Low Maintenance" badge

    @field_validator("fuel_type")
    @classmethod
    def fuel_type_is_known(cls, v: str) -> str:
        if v not in FUEL_TYPES:
            raise ValueError(f"unknown fuel_type {v!r}; must be one of {sorted(FUEL_TYPES)}")
        return v

    @field_validator("transmission")
    @classmethod
    def transmission_is_known(cls, v: str) -> str:
        if v not in TRANSMISSIONS:
            raise ValueError(f"unknown transmission {v!r}; must be one of {sorted(TRANSMISSIONS)}")
        return v

    @field_validator("seats")
    @classmethod
    def seats_in_range(cls, v: int) -> int:
        if v not in VALID_SEATS:
            raise ValueError(f"seats={v} is not a realistic seat count; must be one of {sorted(VALID_SEATS)}")
        return v

    @field_validator("year")
    @classmethod
    def year_is_recent(cls, v: int) -> int:
        if not (2015 <= v <= 2027):
            raise ValueError(f"year={v} is outside the supported listing range (2015-2027)")
        return v

    @field_validator("purchase_price")
    @classmethod
    def purchase_price_is_realistic(cls, v: float) -> float:
        if not (150_000 <= v <= 25_000_000):
            raise ValueError(f"purchase_price={v} is outside a realistic INR range")
        return v

    @field_validator("rental_price_per_day")
    @classmethod
    def rental_price_is_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("rental_price_per_day must be positive")
        return v

    @field_validator("rating")
    @classmethod
    def rating_in_range(cls, v: float) -> float:
        if not (0.0 <= v <= 5.0):
            raise ValueError(f"rating={v} must be between 0 and 5")
        return v

    @model_validator(mode="after")
    def category_seat_consistency(self) -> "Car":
        # e.g. a Tata Altroz (Hatchback) must be a 5-seater — never 7.
        if self.category in FIVE_SEATER_ONLY_CATEGORIES and self.seats != 5:
            raise ValueError(
                f"{self.brand} {self.model} is a {self.category} and must have 5 seats, got {self.seats}"
            )
        return self

    @model_validator(mode="after")
    def mileage_matches_fuel_type(self) -> "Car":
        if self.fuel_type == "Electric":
            if self.range_km is None or not (80 <= self.range_km <= 700):
                raise ValueError(f"Electric car must have a realistic range_km (80-700), got {self.range_km}")
            if self.mileage_kmpl is not None:
                raise ValueError("Electric cars should not have mileage_kmpl (use range_km)")
        else:
            if self.mileage_kmpl is not None and not (5 <= self.mileage_kmpl <= 35):
                raise ValueError(f"mileage_kmpl={self.mileage_kmpl} is outside a realistic range (5-35 km/l)")
        return self


class RankedCar(Car):
    match_score: int
    why_it_matches: str
    score_breakdown: dict[str, float] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Preferences (exact shape requested by the brief)
# ---------------------------------------------------------------------------

class CarPreferences(BaseModel):
    intent: Optional[Literal["buy", "rent"]] = None
    use_case: Optional[str] = None
    category: Optional[str] = None
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    currency: str = "INR"
    target_date: Optional[str] = None
    rental_duration_days: Optional[int] = None
    passengers: Optional[int] = None
    location: Optional[str] = None
    fuel_type: Optional[str] = None
    transmission: Optional[str] = None
    preferred_brands: list[str] = Field(default_factory=list)
    required_features: list[str] = Field(default_factory=list)

    def missing_required_fields(self) -> list[str]:
        """Fields the interview still needs, in ask-order."""
        required_order = [
            "intent",
            "category",
            "budget_max",
            "passengers",
            "location",
            "target_date",
        ]
        missing = [f for f in required_order if getattr(self, f) in (None, "")]
        if self.intent == "rent" and self.rental_duration_days is None:
            missing.insert(missing.index("target_date") + 1 if "target_date" in missing else len(missing),
                            "rental_duration_days")
        return missing

    def is_complete(self) -> bool:
        return len(self.missing_required_fields()) == 0


# ---------------------------------------------------------------------------
# Booking / Payment
# ---------------------------------------------------------------------------

class BookingInfo(BaseModel):
    name: str
    email: EmailStr
    phone: str
    car_id: str
    intent: Literal["buy", "rent"]
    delivery_or_pickup_location: str
    pickup_date: Optional[str] = None
    return_date: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def phone_looks_valid(cls, v: str) -> str:
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) < 7:
            raise ValueError("phone number looks too short")
        return v


class PaymentInfo(BaseModel):
    method: Literal["UPI", "Credit Card", "Net Banking"]
    amount: float
    status: Literal["pending", "paid", "failed"] = "pending"
    transaction_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Session state (the thing that must never forget anything)
# ---------------------------------------------------------------------------

Stage = Literal[
    "interview", "research", "rank", "recommend", "select", "book", "pay", "confirm"
]


class SessionState(BaseModel):
    session_id: str
    stage: Stage = "interview"
    preferences: CarPreferences = Field(default_factory=CarPreferences)
    conversation: list[dict] = Field(default_factory=list)  # [{role, content}]
    search_status: Optional[str] = None
    search_results: list[Car] = Field(default_factory=list)
    ranked_results: list[RankedCar] = Field(default_factory=list)
    selected_car_id: Optional[str] = None
    booking: Optional[BookingInfo] = None
    payment: Optional[PaymentInfo] = None
    confirmed: bool = False


# ---------------------------------------------------------------------------
# API I/O
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str


class UIBlock(BaseModel):
    type: str
    payload: dict


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    stage: Stage
    ui_blocks: list[UIBlock] = Field(default_factory=list)
    mcp_app: Optional[dict] = None
    payment_status: Optional[Literal["pending", "paid", "failed"]] = None
    transaction_id: Optional[str] = None
    debug: Optional[dict] = None
