# Architecture

```mermaid
flowchart TD
    U[User - Chat UI] -->|POST /api/chat| API[FastAPI]
    API --> SESS[Session Store - SQLite]
    API --> AGENT[Car Matchmaker DeepAgent]
    AGENT --> INT[Interview Sub-step]
    AGENT --> RES[Marketplace Research Sub-step]
    AGENT --> RANK[Ranking Sub-step]
    RES --> TOOLS[Marketplace Tools]
    TOOLS --> DB[(SQLite - cars)]
    RANK --> A2UI[A2UI Descriptor Builder]
    A2UI --> U
    U -->|select car| API
    API --> BOOKMCP[MCP App: Booking Form]
    BOOKMCP --> U
    U -->|submit booking| API
    API --> PAYMCP[MCP App: Mock Checkout]
    PAYMCP --> U
    U -->|pay| API
    API --> CONF[Confirmation]
    CONF --> U

    subgraph Observability
      OTEL[OpenTelemetry Tracer]
      LF[Langfuse - optional]
    end
    AGENT -.-> OTEL
    OTEL -.-> LF
```

## Layers

1. **API layer** (`app/api`) — thin FastAPI routers, Pydantic I/O models only.
2. **Agent layer** (`app/agents`) — a single `CarMatchmakerAgent` orchestrator
   ("DeepAgent"-style planner/executor) that owns the stage machine
   `interview → research → rank → recommend → book → pay → confirm`, delegating
   each stage to a focused function/tool rather than a monolithic prompt.
3. **State layer** (`app/state`) — `SessionState` (Pydantic) persisted to SQLite
   as JSON per `session_id`; `CarPreferences` sub-model exactly as specified in
   the brief.
4. **Tools layer** (`app/tools`) — pure functions the agent calls:
   `search_cars`, `get_car`, `check_availability`, `filter_cars`, `compare_cars`.
5. **Marketplace layer** (`app/marketplace`) — deterministic generator producing
   150+ realistic listings into SQLite (`data/cars.json` is the seed source of
   truth, imported at startup).
6. **MCP layer** (`app/mcp`) — two MCP Apps (`booking`, `payment`) each exposing
   a JSON-schema form description + a submit handler, following the MCP Apps
   pattern of "UI resource + tool call" so the same schema renders identically
   in chat.
7. **A2UI layer** (`app/a2ui`) — builds Agent-to-UI declarative component trees
   (progress trackers, car catalogue, comparison table) that the frontend
   renders generically via `frontend/src/a2ui/A2UIRenderer.tsx`, so the backend
   drives UI shape without the frontend hardcoding each screen.
8. **Frontend** (`frontend/src`) — Vite + React + TS. `ChatWindow` is the single
   source of truth; every agent turn can attach zero or more A2UI blocks or one
   MCP App block, rendered inline in the transcript.

## Why one DeepAgent instead of many micro-agents
The brief explicitly says: *"Do NOT artificially create agents if a simple
tool/state transition is better."* Interview slot-filling, filtering, and
ranking are deterministic-enough state transitions with an LLM assist for NLU;
splitting them into separate autonomous agents would add coordination
overhead with no behavioral benefit for a hackathon scope. We use **one**
orchestrating agent (`langchain`/`deepagents`-based when available, with a
deterministic fallback), with clearly separated tool functions — this keeps
the "multistep agent" requirement genuine (visible, inspectable stage
transitions + tool calls) without manufacturing agent-to-agent chatter.
