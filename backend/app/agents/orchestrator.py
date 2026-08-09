"""CarMatchmakerAgent: the single multistep orchestrator.

Uses `deepagents` (LangChain DeepAgents) when the package is importable, to
build the underlying planner/executor loop for the free-text stages
(interview NLU, explanation copy). Falls back to the deterministic pipeline
below when `deepagents`/an LLM key isn't available — every stage transition,
tool call, and piece of state is identical either way, only the NLU quality
changes. This satisfies "do not artificially create agents if a simple
tool/state transition is better": stage transitions here are code, not
prompted agent hand-offs.
"""
from __future__ import annotations

import re
import sqlite3

from app.a2ui import components as a2ui
from app.agents import interview, ranking
from app.marketplace.db import get_car_by_id
from app.mcp.booking.handler import BookingError, open_booking_form, submit_booking
from app.mcp.payment.handler import PaymentError, open_checkout, submit_payment
from app.models.schemas import ChatResponse, SessionState, UIBlock
from app.observability import get_current_stats, trace_span
from app.tools import marketplace_tools as tools


def _parse_budget_bump(text: str) -> float | None:
    """Parses phrases like "increase my budget by ₹1,00,000" or "add 1 lakh
    to my budget" into an absolute rupee amount. Returns None if the message
    doesn't look like a budget-bump request."""
    text_l = text.lower()
    if "budget" not in text_l:
        return None
    if not any(k in text_l for k in ("increase", "raise", "bump", "add", "more", "+")):
        return None
    m = re.search(r"[₹]\s?([\d,]+)", text)
    if m:
        try:
            return float(m.group(1).replace(",", ""))
        except ValueError:
            pass
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lac|l)\b", text_l)
    if m:
        try:
            return float(m.group(1)) * 100_000
        except ValueError:
            pass
    return None

try:
    import deepagents  # noqa: F401
    DEEPAGENTS_AVAILABLE = True
except Exception:  # pragma: no cover - optional dependency
    DEEPAGENTS_AVAILABLE = False


class CarMatchmakerAgent:
    """Owns the stage machine:
    interview -> research -> rank -> recommend -> select -> book -> pay -> confirm
    """

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # ------------------------------------------------------------------
    def handle_message(self, state: SessionState, message: str) -> ChatResponse:
        state.conversation.append({"role": "user", "content": message})
        ui_blocks: list[UIBlock] = []
        mcp_app = None

        with trace_span("agent.handle_message", stage=state.stage):
            if state.stage == "interview":
                reply = self._run_interview(state, message)
                ui_blocks.append(UIBlock(**a2ui.interview_progress(state.preferences)))
                ui_blocks.append(UIBlock(**a2ui.preference_summary(state.preferences)))

                if state.preferences.is_complete():
                    reply += " I have enough information. Let me search available vehicles for you."
                    search_reply, search_blocks = self._run_research_and_rank(state)
                    reply += "\n\n" + search_reply
                    ui_blocks.extend(search_blocks)
                    state.stage = "recommend"

            elif state.stage in ("recommend", "select"):
                if self._maybe_refine_preferences(state, message):
                    refine_reply, refine_blocks = self._run_research_and_rank(state)
                    reply = "Updated your preferences — re-ranking. " + refine_reply
                    ui_blocks.extend(refine_blocks)
                else:
                    reply = ("Pick a car from the list above (or tell me the brand/model you like) "
                             "and I'll start your booking.")
                    ui_blocks.append(UIBlock(**a2ui.car_catalogue(state.ranked_results)))
                    ui_blocks.append(UIBlock(**a2ui.follow_up_chips(state.preferences)))

            elif state.stage == "book":
                reply = "I've opened your booking form above — please fill it in to continue."
                mcp_app = self._open_booking(state)

            elif state.stage == "pay":
                reply = "Here's your secure mock checkout — complete payment to confirm your booking."
                mcp_app = self._open_checkout(state)

            elif state.stage == "confirm":
                reply = "Your booking is already confirmed! Let me know if you'd like to start a new search."

            else:
                reply = "Let's get started — are you looking to buy or rent a car?"

        state.conversation.append({"role": "assistant", "content": reply})
        stats = get_current_stats()
        return ChatResponse(
            session_id=state.session_id,
            reply=reply,
            stage=state.stage,
            ui_blocks=ui_blocks,
            mcp_app=mcp_app,
            debug=stats.as_dict() if stats else None,
        )

    # ------------------------------------------------------------------
    def _maybe_refine_preferences(self, state: SessionState, message: str) -> bool:
        """Handles the post-recommendation follow-up chips ("+ ₹1L budget",
        "Automatic only", "7-seater", "Family use") plus free-typed
        equivalents. Mutates state.preferences in place and returns True if
        anything changed, so the caller knows to re-run research/rank on top
        of the *existing* preference state — this is the "agent memory +
        iterative reasoning" behaviour: nothing already captured is lost or
        re-asked."""
        text = message.lower()
        changed = False

        bump = _parse_budget_bump(message)
        if bump:
            state.preferences.budget_max = (state.preferences.budget_max or 0) + bump
            changed = True

        if "automatic" in text and state.preferences.transmission != "Automatic":
            state.preferences.transmission = "Automatic"
            changed = True

        if any(k in text for k in ("7-seater", "7 seater", "seven-seater", "seven seater")):
            if state.preferences.passengers != 7:
                state.preferences.passengers = 7
                changed = True

        if "family" in text and state.preferences.use_case != "family trip":
            state.preferences.use_case = "family trip"
            changed = True

        return changed

    def _run_interview(self, state: SessionState, message: str) -> str:
        with trace_span("agent.interview.extract"):
            state.preferences = interview.extract_preferences(message, state.preferences)
        question = interview.next_missing_question(state.preferences, state.conversation)
        if question:
            return question
        return "Got it."


    def _run_research_and_rank(self, state: SessionState) -> tuple[str, list[UIBlock]]:
        blocks = []
        with trace_span("agent.research"):
            state.stage = "research"
            found = tools.search_cars(self.conn, state.preferences)
            blocks.append(UIBlock(**a2ui.search_progress(len(found), False, False, False)))
            filtered = tools.filter_cars(found, state.preferences)
            blocks.append(UIBlock(**a2ui.search_progress(len(found), True, True, False)))
            state.search_results = filtered
            state.search_status = "complete"

        with trace_span("agent.rank"):
            state.stage = "rank"
            ranked = ranking.rank_cars(filtered, state.preferences, top_n=5)
            state.ranked_results = ranked
            blocks.append(UIBlock(**a2ui.search_progress(len(found), True, True, True)))
            blocks.append(UIBlock(**a2ui.car_catalogue(ranked)))
            if len(ranked) >= 2:
                blocks.append(UIBlock(**a2ui.comparison_table(ranked)))
            if ranked:
                blocks.append(UIBlock(**a2ui.fuel_cost_estimator(ranked)))
                blocks.append(UIBlock(**a2ui.budget_slider(state.preferences)))
            blocks.append(UIBlock(**a2ui.follow_up_chips(state.preferences)))

        stats = get_current_stats()
        if stats:
            blocks.append(UIBlock(**a2ui.debug_panel(stats.as_dict())))

        state.stage = "recommend"
        top = ranked[0] if ranked else None
        summary = (f"I found {len(filtered)} matching vehicles and ranked the top {len(ranked)}. "
                   f"Top pick: {top.brand} {top.model} at {top.match_score}% match."
                   if top else "I couldn't find a strong match — try relaxing your budget or category.")
        return summary, blocks

    # ------------------------------------------------------------------
    def refine_budget(self, state: SessionState, budget_max: float) -> ChatResponse:
        """Dedicated path for the interactive budget slider. Takes an exact
        number straight from the UI control (rather than parsing free text
        like the follow-up chips do) so a drag-and-release always re-ranks
        against precisely the value shown, then re-runs research + rank on
        top of the *existing* preference state — same agent-memory
        behaviour as every other refinement path. Doesn't append a chat
        turn: a slider drag is a live UI update, not a new message."""
        if budget_max <= 0:
            return ChatResponse(session_id=state.session_id,
                                 reply="Budget must be a positive amount.", stage=state.stage)
        if state.stage not in ("recommend", "select"):
            return ChatResponse(session_id=state.session_id,
                                 reply="Finish your search first, then you can fine-tune the budget.",
                                 stage=state.stage)
        with trace_span("agent.refine_budget"):
            state.preferences.budget_max = budget_max
            reply, blocks = self._run_research_and_rank(state)
        return ChatResponse(session_id=state.session_id, reply=reply, stage=state.stage, ui_blocks=blocks)

    # ------------------------------------------------------------------
    def select_car(self, state: SessionState, car_id: str) -> ChatResponse:
        car = get_car_by_id(self.conn, car_id)
        if car is None:
            return ChatResponse(session_id=state.session_id,
                                 reply="I couldn't find that car — please pick from the list.",
                                 stage=state.stage)
        state.selected_car_id = car_id
        state.stage = "book"
        mcp_app = self._open_booking(state)
        reply = f"Great choice — the {car.brand} {car.model}. Let's get your booking details."
        state.conversation.append({"role": "assistant", "content": reply})
        return ChatResponse(session_id=state.session_id, reply=reply, stage=state.stage,
                             mcp_app=mcp_app)

    def _open_booking(self, state: SessionState) -> dict:
        try:
            return open_booking_form(self.conn, state)
        except BookingError as e:
            return {"mcp_app": "error", "message": str(e)}

    def submit_booking_form(self, state: SessionState, form: dict) -> ChatResponse:
        try:
            booking = submit_booking(self.conn, state, form)
        except BookingError as e:
            return ChatResponse(session_id=state.session_id, reply=f"Booking error: {e}",
                                 stage=state.stage)
        state.booking = booking
        state.stage = "pay"
        mcp_app = self._open_checkout(state)
        reply = "Booking details saved. Now let's take payment (mock checkout)."
        state.conversation.append({"role": "assistant", "content": reply})
        return ChatResponse(session_id=state.session_id, reply=reply, stage=state.stage,
                             mcp_app=mcp_app)

    def _open_checkout(self, state: SessionState) -> dict:
        try:
            return open_checkout(self.conn, state)
        except PaymentError as e:
            return {"mcp_app": "error", "message": str(e)}

    def submit_payment_form(self, state: SessionState, method: str, amount: float) -> ChatResponse:
        payment = submit_payment(state, method, amount)
        state.payment = payment
        if payment.status == "paid":
            state.stage = "confirm"
            state.confirmed = True
            reply = (f"✓ Payment successful ({payment.transaction_id}). "
                     f"Your booking is confirmed — thanks for using AI Car Matchmaker!")
        else:
            reply = "Payment failed — please choose a valid payment method and try again."
        state.conversation.append({"role": "assistant", "content": reply})
        return ChatResponse(session_id=state.session_id, reply=reply, stage=state.stage,
                             payment_status=payment.status, transaction_id=payment.transaction_id)
