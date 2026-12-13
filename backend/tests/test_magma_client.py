"""F01: whitelist, token, kuota, cache, fixture/live."""
from __future__ import annotations

import httpx
import pytest
import respx

from app.core.config import get_settings
from app.magma.client import MagmaClient, MagmaUnavailable, MemoryCacheStore
from app.magma.quota import DAILY_LIMIT, QuotaBlocked, QuotaGuard
from app.magma.service import MagmaService
from app.magma.token import MemoryTokenStore, TokenManager, TokenUnavailable
from app.magma.whitelist import EndpointNotAllowed, check_wms_params, match

BASE = "https://magma.test/data"


class Clock:
    def __init__(self, t: float = 1_800_000_000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


# ---------- whitelist ----------
@pytest.mark.parametrize("path,name", [
    ("/api/v2/volcano/var", "var_latest"),
    ("/api/v2/volcano/var/filter", "var_filter"),
    ("/api/v2/volcano/var/MER", "var_code"),
    ("/api/v2/volcano/var/MER/202612050600", "var_notice"),
    ("/api/v2/volcano/ven/latest", "ven_latest"),
    ("/api/v2/volcano/ven/1ab9e0cb", "ven_detail"),
    ("/api/v2/area/provinces/34/cities", "cities"),
    ("/api/public/geohazard/my-location", "my_location"),
    ("/api/public/cap/vona/latest/263300", "cap_vona_latest"),
])
def test_whitelist_match(path, name):
    assert match("GET", path)[0].name == name


@pytest.mark.parametrize("method,path", [
    ("GET", "/api/v2/users"), ("GET", "/api/v1/home/gunung-api/status"), ("DELETE", "/api/v2/volcano/var"),
    ("GET", "/api/v2/volcano/var/../../admin"), ("POST", "/api/v2/volcano/var"),
])
def test_whitelist_rejects(method, path):
    with pytest.raises(EndpointNotAllowed):
        match(method, path)


def test_wms_only_official_layers():
    check_wms_params({"request": "GetFeatureInfo", "layers": "pmbgi:ga_rek"})
    check_wms_params({"request": "GetMap", "layers": "pmbgi:prakiraan_2026_12"})
    for bad in ({"request": "GetCapabilities", "layers": "pmbgi:ga_rek"},
                {"request": "GetMap", "layers": "ga_rek"},
                {"request": "GetMap", "layers": "stakeholder_pvmbg:Jabar_Zonasi"},
                {"request": "GetMap", "layers": "pmbgi:prakiraan_2026_01"}):
        with pytest.raises(EndpointNotAllowed):
            check_wms_params(bad)


def test_client_never_sends_non_whitelisted(fake_kv):
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route().respond(200, json={})
        c = MagmaClient("live", BASE, MemoryCacheStore(), http=httpx.Client())
        with pytest.raises(EndpointNotAllowed):
            c.get("/api/v2/secret")
        assert route.call_count == 0


# ---------- kuota ----------
def test_quota_per_minute_and_daily(fake_kv):
    clock = Clock()
    q = QuotaGuard(fake_kv, per_minute=3, daily_soft_limit=5, clock=clock)
    for _ in range(3):
        q.acquire("var_latest", 2)
    with pytest.raises(QuotaBlocked):
        q.acquire("var_latest", 2)
    clock.t += 60
    q.acquire("var_latest", 2)
    q.acquire("var_latest", 2)  # total 5 -> batas lunak tercapai
    with pytest.raises(QuotaBlocked):
        q.acquire("press_release", 2)  # prioritas biasa ditahan
    q.acquire("ven_latest", 1)  # prioritas tinggi tetap jalan
    u = q.usage()
    assert u["used"] == 6 and u["by_endpoint"]["var_latest"] == 5


def test_quota_day_resets_at_07_wib():
    from datetime import datetime, timezone

    from app.magma.quota import quota_day
    assert quota_day(datetime(2026, 12, 12, 23, 59, tzinfo=timezone.utc)) == "2026-12-12"  # 06.59 WIB
    assert quota_day(datetime(2026, 12, 13, 0, 0, tzinfo=timezone.utc)) == "2026-12-13"    # 07.00 WIB


def test_daily_hard_limit_applies_to_priority_endpoints(fake_kv):
    q = QuotaGuard(fake_kv, clock=Clock())
    day = q.usage()["day_utc"]
    fake_kv.set(f"quota:{day}:total", DAILY_LIMIT - 1)
    q.acquire("ven_latest", 1)
    with pytest.raises(QuotaBlocked, match="Batas harian"):
        q.acquire("ven_latest", 1)
    assert q.usage()["used"] == DAILY_LIMIT


# ---------- token ----------
def test_token_at_most_one_login_in_10_minutes(fake_kv):
    clock = Clock()
    calls = []

    def login():
        calls.append(clock())
        return "tok-1", 624

    tm = TokenManager(MemoryTokenStore(), login, fake_kv, clock=clock)
    assert tm.get() == "tok-1"
    for _ in range(20):  # 10 menit penuh dengan token ditolak terus
        clock.t += 30
        with pytest.raises(TokenUnavailable):
            tm.on_unauthorized()
    assert len(calls) == 1
    assert fake_kv.get("magma:degraded")
    clock.t += 3600
    assert tm.on_unauthorized() == "tok-1"
    assert len(calls) == 2


def test_token_reuses_stored_token(fake_kv):
    store = MemoryTokenStore("tersimpan", None)
    tm = TokenManager(store, lambda: pytest.fail("tidak boleh login"), fake_kv)
    assert tm.get() == "tersimpan"


def test_token_cross_process_guard(fake_kv):
    clock = Clock()
    fake_kv.set("magma:last_login_epoch", clock() - 120)  # proses lain login 2 menit lalu
    tm = TokenManager(MemoryTokenStore(), lambda: ("x", 1), fake_kv, clock=clock)
    with pytest.raises(TokenUnavailable):
        tm.get()


def test_failed_login_cooldown_survives_empty_valkey(fake_kv):
    clock, store, calls = Clock(), MemoryTokenStore(), []

    def login():
        calls.append(clock())
        if len(calls) == 1:
            raise TokenUnavailable("timeout sintetis")
        return "token-sintetis", 10

    with pytest.raises(TokenUnavailable, match="timeout sintetis"):
        TokenManager(store, login, fake_kv, clock=clock).get()
    assert store.token is None
    assert store.logged_in_at is not None
    fake_kv.flushall()  # simulasi cache hilang; penyimpanan token tetap ada
    clock.t += 3599
    with pytest.raises(TokenUnavailable, match="ditahan"):
        TokenManager(store, login, fake_kv, clock=clock).get()
    assert len(calls) == 1
    clock.t += 1
    assert TokenManager(store, login, fake_kv, clock=clock).get() == "token-sintetis"
    assert len(calls) == 2


def test_db_token_store_persists_failed_attempt_without_token(db, fake_kv):
    from app.magma.token import DbTokenStore

    clock, store = Clock(), DbTokenStore()

    def login():
        raise TokenUnavailable("timeout sintetis")

    with pytest.raises(TokenUnavailable, match="timeout sintetis"):
        TokenManager(store, login, fake_kv, clock=clock).get()
    token, attempted_at = store.load()
    assert token is None and attempted_at is not None
    fake_kv.flushall()
    clock.t += 60
    with pytest.raises(TokenUnavailable, match="ditahan"):
        TokenManager(DbTokenStore(), lambda: pytest.fail("login terlalu cepat"), fake_kv, clock=clock).get()


# ---------- live: 429, 401, cache ----------
def _live(fake_kv, clock):
    q = QuotaGuard(fake_kv, clock=clock)
    c = MagmaClient("live", BASE, MemoryCacheStore(), quota=q, http=httpx.Client(), clock=clock)
    c.tokens = TokenManager(MemoryTokenStore("tok", None), lambda: ("tok2", 10), fake_kv, clock=clock)
    return c


def test_429_honours_retry_after_and_serves_stale(fake_kv):
    clock = Clock()
    c = _live(fake_kv, clock)
    with respx.mock() as mock:
        route = mock.get(f"{BASE}/api/v2/volcano/ven/latest")
        route.respond(200, json={"success": True, "data": {"id": "a"}})
        assert c.get("/api/v2/volcano/ven/latest", ttl_s=60).payload["data"]["id"] == "a"
        clock.t += 120
        route.respond(429, headers={"Retry-After": "300"})
        r = c.get("/api/v2/volcano/ven/latest", ttl_s=60)
        assert r.stale and r.payload["data"]["id"] == "a"
        assert 299 <= c.quota.blocked_for() <= 300
        n = route.call_count
        clock.t += 100  # masih dalam masa jeda: tidak ada request baru
        c.get("/api/v2/volcano/ven/latest", ttl_s=60)
        assert route.call_count == n
        clock.t += 250
        route.respond(200, json={"success": True, "data": {"id": "b"}})
        assert c.get("/api/v2/volcano/ven/latest", ttl_s=60).payload["data"]["id"] == "b"


def test_bearer_sent_and_cache_hit(fake_kv):
    clock = Clock()
    c = _live(fake_kv, clock)
    with respx.mock() as mock:
        route = mock.get(f"{BASE}/api/v2/volcano/list").respond(200, json=[])
        c.get("/api/v2/volcano/list", ttl_s=600)
        c.get("/api/v2/volcano/list", ttl_s=600)
        assert route.call_count == 1
        assert route.calls[0].request.headers["authorization"] == "Bearer tok"


def test_public_endpoint_without_token(fake_kv):
    clock = Clock()
    c = _live(fake_kv, clock)
    with respx.mock() as mock:
        route = mock.get(f"{BASE}/api/public/geohazard/my-location").respond(200, json={"success": True, "data": {}})
        c.get("/api/public/geohazard/my-location", {"lat": "-7.542", "lng": "110.446"})
        assert "authorization" not in route.calls[0].request.headers


def test_unavailable_without_cache(fake_kv):
    clock = Clock()
    c = _live(fake_kv, clock)
    with respx.mock() as mock:
        mock.get(f"{BASE}/api/v2/volcano/vona/latest").respond(500)
        with pytest.raises(MagmaUnavailable):
            c.get("/api/v2/volcano/vona/latest")


# ---------- fixture ----------
def test_fixture_mode_same_caller_code():
    c = MagmaClient("fixture", BASE, MemoryCacheStore(), fixtures_dir=get_settings().fixtures_dir)
    vs = MagmaService(c).volcanoes().data
    mer = next(v for v in vs if v["code"] == "MER")
    assert mer["status_text"] == "Level III (Siaga)" and mer["level"] == 3
    assert vs[0]["level"] >= vs[-1]["level"]  # urut level tertinggi dulu


def test_volcano_status_timestamp_tracks_status_cache():
    clock = Clock()
    client = MagmaClient("fixture", BASE, MemoryCacheStore(), fixtures_dir=get_settings().fixtures_dir, clock=clock)
    service = MagmaService(client)
    first = service.volcanoes()
    clock.t += 301
    refreshed = service.volcanoes()
    assert (refreshed.fetched_at - first.fetched_at).total_seconds() == 301
    assert refreshed.data == first.data


def test_my_location_rounding_and_cache():
    c = MagmaClient("fixture", BASE, MemoryCacheStore(), fixtures_dir=get_settings().fixtures_dir)
    s = MagmaService(c)
    a = s.my_location(-7.54213, 110.44587)
    b = s.my_location(-7.5418, 110.4461)
    assert a.data["volcano"]["namobj"] == "MERAPI"
    assert a.data["ground_movement"]["unsur"] == "Tinggi"
    assert "V-VI MMI" in a.data["earthquake"]["namobj"]
    assert b.fetched_at == a.fetched_at  # titik bulat sama -> cache, tanpa panggilan baru
    assert list(c.cache.rows) == [("my_location", "/api/public/geohazard/my-location?lat=-7.542&lng=110.446")]
