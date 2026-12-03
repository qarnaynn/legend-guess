import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from twenty import api, db, game

HOST = "http://127.0.0.1:8401"
PAGE = "http://127.0.0.1:8401"
POSTGRES = os.environ.get("TEST_DATABASE_URL", "")
TABLES = "games, login_fails, resets, sessions, players, checkpoints, checkpoint_blobs, checkpoint_writes, checkpoint_migrations"


def fresh_postgres():
    import psycopg

    with psycopg.connect(POSTGRES, autocommit=True) as connection:
        connection.execute(f"DROP TABLE IF EXISTS {TABLES} CASCADE")


@pytest.fixture(autouse=True)
def practice_mode(monkeypatch, tmp_path):
    for name in ("OPENAI_API_KEY", "MAIL_ADDRESS", "MAIL_APP_PASSWORD", "MAIL_SERVER", "MAIL_PORT", "APP_URL"):
        monkeypatch.setenv(name, "")
    monkeypatch.setenv("OPENAI_MODEL", "fake")
    monkeypatch.setenv("LEGEND_GUESS_HOME", str(tmp_path / "home"))
    if POSTGRES:
        fresh_postgres()
        url = POSTGRES
    else:
        url = f"sqlite:///{tmp_path / 'game.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    db.connect(url)
    api.store = game.Store(url)
    yield
    api.store.close()
    db.close()


@pytest.fixture
def client():
    with TestClient(api.app, base_url=HOST, headers={"origin": PAGE}) as found:
        yield found


@pytest.fixture
def player(client):
    response = client.post("/api/auth/register",
                           json={"email": "mei@example.test", "username": "mei", "password": "secret-pass-1"})
    assert response.status_code == 200
    return response.json()
