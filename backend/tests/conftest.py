import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from app.marketplace.data_gen import write_seed_file
from app.marketplace.db import get_connection, seed_cars_if_empty


@pytest.fixture()
def temp_seed(tmp_path):
    seed_path = tmp_path / "cars.json"
    write_seed_file(seed_path, min_count=150, seed=42)
    return seed_path


@pytest.fixture()
def conn(temp_seed, tmp_path):
    db_path = str(tmp_path / "test.db")
    c = get_connection(db_path)
    seed_cars_if_empty(c, temp_seed)
    yield c
    c.close()


@pytest.fixture()
def api_client(temp_seed, tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "api_test.db"))
    monkeypatch.setenv("SEED_JSON_PATH", str(temp_seed))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    # reload config + main so the env vars above take effect
    import importlib
    from app import config as config_module
    importlib.reload(config_module)
    from app import main as main_module
    importlib.reload(main_module)

    from fastapi.testclient import TestClient
    with TestClient(main_module.app) as client:
        yield client
