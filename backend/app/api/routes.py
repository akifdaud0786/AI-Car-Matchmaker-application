from __future__ import annotations

import sqlite3
import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.agents.orchestrator import CarMatchmakerAgent
from app.marketplace.db import (
    all_cars, get_car_by_id, load_session, save_session, seed_cars_if_empty,
)
from app.models.schemas import (
    ChatRequest, ChatResponse, Car, CarPreferences, SessionState,
)
from app.observability import run_context, trace_span

router = APIRouter()


def get_db(request: Request) -> sqlite3.Connection:  # pragma: no cover - wired in main.py
    return request.app.state.db


def _get_or_create_session(conn: sqlite3.Connection, session_id: str | None) -> SessionState:
    if session_id:
        existing = load_session(conn, session_id)
        if existing:
            return existing
    new_id = session_id or str(uuid.uuid4())
    state = SessionState(session_id=new_id)
    save_session(conn, state)
    return state


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/session")
def create_session(request: Request):
    conn = request.app.state.db
    state = SessionState(session_id=str(uuid.uuid4()))
    save_session(conn, state)
    return {"session_id": state.session_id}


@router.get("/session/{session_id}")
def get_session(session_id: str, request: Request):
    conn = request.app.state.db
    state = load_session(conn, session_id)
    if not state:
        raise HTTPException(404, "session not found")
    return state


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request):
    conn = request.app.state.db
    with run_context(), trace_span("api.chat"):
        state = _get_or_create_session(conn, payload.session_id)
        agent = CarMatchmakerAgent(conn)
        response = agent.handle_message(state, payload.message)
        save_session(conn, state)
    return response


class SelectCarRequest(BaseModel):
    session_id: str
    car_id: str


@router.post("/select-car", response_model=ChatResponse)
def select_car(payload: SelectCarRequest, request: Request):
    conn = request.app.state.db
    state = load_session(conn, payload.session_id)
    if not state:
        raise HTTPException(404, "session not found")
    agent = CarMatchmakerAgent(conn)
    response = agent.select_car(state, payload.car_id)
    save_session(conn, state)
    return response


class RefineBudgetRequest(BaseModel):
    session_id: str
    budget_max: float


@router.post("/refine-budget", response_model=ChatResponse)
def refine_budget(payload: RefineBudgetRequest, request: Request):
    conn = request.app.state.db
    state = load_session(conn, payload.session_id)
    if not state:
        raise HTTPException(404, "session not found")
    agent = CarMatchmakerAgent(conn)
    response = agent.refine_budget(state, payload.budget_max)
    save_session(conn, state)
    return response


class SearchRequest(BaseModel):
    session_id: str | None = None
    preferences: CarPreferences


@router.post("/search")
def search(payload: SearchRequest, request: Request):
    from app.tools import marketplace_tools as tools
    conn = request.app.state.db
    found = tools.search_cars(conn, payload.preferences)
    filtered = tools.filter_cars(found, payload.preferences)
    return {"count": len(filtered), "cars": filtered}


@router.get("/cars/{car_id}", response_model=Car)
def get_car(car_id: str, request: Request):
    conn = request.app.state.db
    car = get_car_by_id(conn, car_id)
    if not car:
        raise HTTPException(404, "car not found")
    return car


class BookingRequest(BaseModel):
    session_id: str
    form: dict


@router.post("/booking", response_model=ChatResponse)
def booking(payload: BookingRequest, request: Request):
    conn = request.app.state.db
    state = load_session(conn, payload.session_id)
    if not state:
        raise HTTPException(404, "session not found")
    agent = CarMatchmakerAgent(conn)
    response = agent.submit_booking_form(state, payload.form)
    save_session(conn, state)
    return response


class PaymentRequest(BaseModel):
    session_id: str
    method: str
    amount: float


@router.post("/payment/mock", response_model=ChatResponse)
def payment_mock(payload: PaymentRequest, request: Request):
    conn = request.app.state.db
    state = load_session(conn, payload.session_id)
    if not state:
        raise HTTPException(404, "session not found")
    agent = CarMatchmakerAgent(conn)
    response = agent.submit_payment_form(state, payload.method, payload.amount)
    save_session(conn, state)
    return response
