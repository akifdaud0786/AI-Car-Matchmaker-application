"""OpenTelemetry tracing, with optional Langfuse export.

Must work with zero configuration: if `opentelemetry` isn't installed or
Langfuse credentials aren't set, tracing degrades to a harmless no-op context
manager rather than raising.
"""
from __future__ import annotations

import contextlib
import contextvars
import os
import time
import uuid

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        ConsoleSpanExporter, SimpleSpanProcessor,
    )

    _provider = TracerProvider()
    # Console export is opt-in (OTEL_CONSOLE_EXPORT=1) so test runs and normal
    # dev servers stay quiet; SimpleSpanProcessor (vs Batch) avoids background
    # flush-after-shutdown noise when the process exits quickly.
    if os.environ.get("OTEL_CONSOLE_EXPORT") == "1":
        _provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(_provider)
    _tracer = trace.get_tracer("ai-car-matchmaker")
    OTEL_AVAILABLE = True
except Exception:  # pragma: no cover - optional dependency
    OTEL_AVAILABLE = False
    _tracer = None

LANGFUSE_ENABLED = bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and
                         os.environ.get("LANGFUSE_SECRET_KEY"))


# ---------------------------------------------------------------------------
# Lightweight run-stats collector, surfaced to the UI as a "debug panel"
# (run id, tool calls, reasoning steps, marketplace scans, latency). This is
# intentionally independent of whether OTEL/Langfuse are configured — it's
# meant to give judges/users a glance at what the agent actually did on this
# turn, even with zero observability credentials set.
# ---------------------------------------------------------------------------

class RunStats:
    def __init__(self) -> None:
        self.run_id = f"run_{uuid.uuid4().hex[:8]}"
        self._start = time.perf_counter()
        self.tool_calls = 0
        self.reasoning_steps = 0
        self.marketplace_scans = 0

    def as_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "tool_calls": self.tool_calls,
            "reasoning_steps": self.reasoning_steps,
            "marketplace_scans": self.marketplace_scans,
            "latency_ms": round((time.perf_counter() - self._start) * 1000, 1),
        }


_current_run: contextvars.ContextVar = contextvars.ContextVar("run_stats", default=None)


@contextlib.contextmanager
def run_context():
    """Opens a fresh RunStats for one API request. trace_span() and the
    record_* helpers below automatically attribute to whichever run is
    currently open, with no explicit passing required."""
    stats = RunStats()
    token = _current_run.set(stats)
    try:
        yield stats
    finally:
        _current_run.reset(token)


def get_current_stats() -> "RunStats | None":
    return _current_run.get()


def record_tool_call(n: int = 1) -> None:
    stats = _current_run.get()
    if stats:
        stats.tool_calls += n


def record_marketplace_scan(n: int) -> None:
    stats = _current_run.get()
    if stats:
        stats.marketplace_scans += n


@contextlib.contextmanager
def trace_span(name: str, **attributes):
    """Wraps a stage of the agent pipeline in a trace span. Always safe to
    call even with no OTEL/Langfuse configured. Also counts as one
    "reasoning step" against the current run, if one is open."""
    stats = _current_run.get()
    if stats:
        stats.reasoning_steps += 1

    if not OTEL_AVAILABLE or _tracer is None:
        yield None
        return
    with _tracer.start_as_current_span(name) as span:
        for k, v in attributes.items():
            try:
                span.set_attribute(k, v if isinstance(v, (str, int, float, bool)) else str(v))
            except Exception:
                pass
        yield span
