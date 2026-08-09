from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.api.routes import router
from app.marketplace.db import get_connection, seed_cars_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn = get_connection(config.DB_PATH)
    seed_cars_if_empty(conn, config.SEED_JSON_PATH)
    app.state.db = conn
    yield
    conn.close()


app = FastAPI(title="AI Car Matchmaker", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
