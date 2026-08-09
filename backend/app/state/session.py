"""Session state lives in app.models.schemas.SessionState; this module
re-exports it so `app/state/` matches the documented project structure and
is the conventional import path for session-related helpers."""
from app.models.schemas import SessionState, Stage  # noqa: F401
