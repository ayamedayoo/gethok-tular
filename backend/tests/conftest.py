"""Test memakai PostGIS sungguhan (TEST_DATABASE_URL) dan fakeredis.

Jalankan DB test:  docker run -d --name gt-test-db -e POSTGRES_USER=gethok -e POSTGRES_PASSWORD=gethok \
                     -e POSTGRES_DB=gethok_test -p 55432:5432 postgis/postgis:16-3.4
Test yang butuh DB otomatis dilewati bila DB tidak bisa dihubungi.
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

_tmp = Path(tempfile.mkdtemp(prefix="gt-test-"))
os.environ.update({
    "APP_ENV": "test",
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL",
                                   "postgresql+psycopg://gethok:gethok@localhost:55432/gethok_test"),
    "JWT_SECRET": "test-secret-" + "x" * 32,
    "FERNET_KEY": Fernet.generate_key().decode(),
    "ED25519_PRIVATE_KEY_PATH": str(_tmp / "ed25519.key"),
    "MAGMA_MODE": "fixture",
    "SEED_DEMO_PASSWORD": "demo-password-untuk-test",
    "NTFY_BASE_URL": "http://ntfy.test",
    "APP_BASE_URL": "https://gethok.test",
    "SCHEDULER_ENABLED": "false",
    "SIMULATION_ENABLED": "false",
    "VALHALLA_URL": "http://valhalla.test",
    "PICKUP_SOLVER_SECONDS": "1",
    "MQTT_ENABLED": "false",
})

import fakeredis  # noqa: E402
import pytest  # noqa: E402
import respx  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core import kv  # noqa: E402
from app.core.config import BACKEND_DIR, get_settings  # noqa: E402
from app.magma import client as client_mod  # noqa: E402

_db_ok: bool | None = None


def db_available() -> bool:
    global _db_ok
    if _db_ok is None:
        try:
            from app.core.db import get_engine
            with get_engine().connect() as c:
                c.execute(text("select 1"))
            _db_ok = True
        except Exception:  # noqa: BLE001
            _db_ok = False
    return _db_ok


@pytest.fixture(autouse=True)
def fake_kv():
    r = fakeredis.FakeRedis(decode_responses=True)
    kv.set_kv_override(r)
    client_mod.set_client(None)
    yield r
    kv.set_kv_override(None)
    client_mod.set_client(None)


@pytest.fixture(scope="session")
def migrated():
    if not db_available():
        pytest.skip("PostGIS test tidak tersedia")
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    from app.core.db import get_engine
    with get_engine().begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    command.upgrade(cfg, "head")
    return True


TABLES = ("evac_pickups", "evac_self_evacuations", "evac_episodes",
          "transparency_log", "alert_deliveries", "alert_targets", "alerts", "checkins", "vulnerable_persons",
          "households", "shelters", "hazard_zones", "road_blocks", "mesh_reports", "mesh_nodes", "sim_events",
          "app_state", "magma_cache", "magma_token", "users", "regions", "visual_frames", "vehicles", "pickup_plans",
          "damage_reports", "subscribers")


@pytest.fixture
def db(migrated):
    from app.core.db import SessionLocal, get_engine
    with get_engine().begin() as c:
        c.execute(text("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY CASCADE"))
    from app.seed import seed_regions, seed_shelters, seed_users
    s = SessionLocal()
    seed_regions(s)
    s.flush()
    seed_shelters(s)
    seed_users(s)
    from app.evac.seed_demo import seed_households
    seed_households(s)
    s.commit()
    yield s
    s.close()


@pytest.fixture
def hazards(db):
    from app.magma.poller import refresh_region_hazards
    refresh_region_hazards()
    db.expire_all()
    return db


@pytest.fixture
def ntfy():
    with respx.mock(assert_all_called=False) as mock:
        route = mock.post("http://ntfy.test/").respond(200, json={"id": "x"})
        yield route


@pytest.fixture
def api(migrated):
    from fastapi.testclient import TestClient

    from app.core.ratelimit import limiter
    from app.main import create_app
    limiter.reset()
    with TestClient(create_app(), base_url="https://testserver") as c:
        yield c


def login(api, username: str) -> dict:
    r = api.post("/api/auth/login", json={"username": username, "password": get_settings().seed_demo_password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
