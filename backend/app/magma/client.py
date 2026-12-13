"""Klien MAGMA: satu-satunya kode yang boleh memanggil API MAGMA (PRD F01).

- Whitelist endpoint (whitelist.py)
- Mode `fixture` (membaca backend/fixtures/magma) atau `live`
- Token: token.py (login maks 1x/jam)
- Kuota: quota.py (50/menit, penghitung harian, Retry-After)
- Cache: setiap respons disimpan dengan fetched_at, source_updated_at, dan hash payload
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Protocol

import httpx

from app.magma.quota import QuotaBlocked, QuotaGuard
from app.magma.token import TokenManager, TokenUnavailable
from app.magma.whitelist import EndpointNotAllowed, check_wms_params, match

log = logging.getLogger("magma.client")


class MagmaUnavailable(RuntimeError):
    """Tidak ada data segar dan tidak ada cache."""


@dataclass
class MagmaResult:
    payload: Any
    fetched_at: datetime
    source_updated_at: datetime | None
    from_cache: bool
    stale: bool = False
    endpoint: str = ""


@dataclass(frozen=True)
class MagmaImage:
    content: bytes
    media_type: str
    fetched_at: datetime
    stale: bool = False


class CacheStore(Protocol):
    def get(self, endpoint: str, key: str) -> tuple[Any, datetime, datetime | None] | None: ...
    def put(self, endpoint: str, key: str, payload: Any, payload_hash: str, fetched_at: datetime,
            source_updated_at: datetime | None) -> None: ...


@dataclass
class MemoryCacheStore:
    rows: dict[tuple[str, str], tuple[Any, datetime, datetime | None, str]] = field(default_factory=dict)

    def get(self, endpoint, key):
        r = self.rows.get((endpoint, key))
        return (r[0], r[1], r[2]) if r else None

    def put(self, endpoint, key, payload, payload_hash, fetched_at, source_updated_at):
        self.rows[(endpoint, key)] = (payload, fetched_at, source_updated_at, payload_hash)


class DbCacheStore:
    def get(self, endpoint, key):
        from app.core.db import session_scope
        from app.core.models import MagmaCache

        with session_scope() as s:
            row = s.get(MagmaCache, (endpoint, key))
            return (row.payload, row.fetched_at, row.source_updated_at) if row else None

    def put(self, endpoint, key, payload, payload_hash, fetched_at, source_updated_at):
        from sqlalchemy.dialects.postgresql import insert

        from app.core.db import session_scope
        from app.core.models import MagmaCache

        stmt = insert(MagmaCache).values(endpoint=endpoint, cache_key=key, payload=payload,
                                         payload_hash=payload_hash, fetched_at=fetched_at,
                                         source_updated_at=source_updated_at)
        stmt = stmt.on_conflict_do_update(
            index_elements=["endpoint", "cache_key"],
            set_={"payload": payload, "payload_hash": payload_hash, "fetched_at": fetched_at,
                  "source_updated_at": source_updated_at})
        with session_scope() as s:
            s.execute(stmt)


def payload_hash(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


_TS_KEYS = ("issued_utc", "iso_datetime", "date", "local_datetime", "issued")


def guess_source_updated_at(payload: Any) -> datetime | None:
    """Cari stempel waktu sumber yang umum di payload MAGMA (tanpa menafsir isi)."""
    obj = payload.get("data") if isinstance(payload, dict) and isinstance(payload.get("data"), dict) else payload
    if isinstance(obj, dict) and isinstance(obj.get("laporan"), dict):
        obj = obj["laporan"]
    if not isinstance(obj, dict):
        return None
    for k in _TS_KEYS:
        v = obj.get(k)
        if isinstance(v, str) and v:
            try:
                dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                continue
            if dt.tzinfo is None:  # waktu lokal MAGMA tanpa zona -> anggap WIB bila time_zone WIB
                from datetime import timedelta
                offs = {"WIB": 7, "WITA": 8, "WIT": 9}.get(str(obj.get("time_zone", "WIB")), 7)
                dt = dt.replace(tzinfo=timezone(timedelta(hours=offs)))
            return dt.astimezone(timezone.utc)
    return None


# Jatah tile peta di dalam kuota MAGMA (60/menit, 5000/hari) agar data status tidak kehabisan jatah.
PETA_PER_MENIT = 25
PETA_PER_HARI = 1500


def _jatah_peta(kv, now: float) -> None:
    menit = f"rl:peta:{int(now // 60)}"
    hari = f"rl:peta:hari:{int(now // 86400)}"
    n = kv.incr(menit)
    if n == 1:
        kv.expire(menit, 120)
    if n > PETA_PER_MENIT:
        raise QuotaBlocked("Jatah tile peta per menit habis", 60 - now % 60)
    h = kv.incr(hari)
    if h == 1:
        kv.expire(hari, 2 * 86400)
    if h > PETA_PER_HARI:
        raise QuotaBlocked("Jatah tile peta harian habis", 86400 - now % 86400)


# PNG 1x1 transparan untuk mode fixture: peta tetap jalan tanpa server MAGMA.
_PNG_KOSONG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000105fe02fea70000000049454e44ae426082"
)
WMS_IMAGE_RETENTION_S = 7 * 86400


def cache_key(path: str, params: dict[str, Any] | None) -> str:
    if not params:
        return path
    return path + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))


@dataclass
class MagmaClient:
    mode: str
    base_url: str
    cache: CacheStore
    quota: QuotaGuard | None = None
    tokens: TokenManager | None = None
    fixtures_dir: Path | None = None
    http: httpx.Client | None = None
    clock: callable = time.time  # type: ignore[valid-type]

    def get(self, path: str, params: dict[str, Any] | None = None, *, ttl_s: int = 300,
            method: str = "GET") -> MagmaResult:
        ep, groups = match(method, path)  # lempar EndpointNotAllowed sebelum apa pun
        if ep.name == "wms":
            check_wms_params({k: str(v) for k, v in (params or {}).items()})
        key = cache_key(path, params)
        now = datetime.fromtimestamp(self.clock(), tz=timezone.utc)
        cached = self.cache.get(ep.name, key)
        if cached and (now - cached[1]).total_seconds() < ttl_s:
            return MagmaResult(cached[0], cached[1], cached[2], True, False, ep.name)

        try:
            if self.mode == "fixture":
                payload = self._fixture(ep.name, groups, params)
            else:
                payload = self._live(ep, path, params)
        except (QuotaBlocked, TokenUnavailable, httpx.HTTPError, MagmaHTTPError) as exc:
            if cached:
                log.warning("MAGMA %s gagal (%s); pakai cache lama", ep.name, exc)
                return MagmaResult(cached[0], cached[1], cached[2], True, True, ep.name)
            raise MagmaUnavailable(str(exc)) from exc

        sua = guess_source_updated_at(payload)
        self.cache.put(ep.name, key, payload, payload_hash(payload), now, sua)
        return MagmaResult(payload, now, sua, False, False, ep.name)

    # ---------------- gambar WMS (proksi peta) ----------------
    def get_image(self, path: str, params: dict[str, Any], *, ttl_s: int = 86400) -> MagmaImage:
        """Gambar WMS (GetMap/GetLegendGraphic) lewat whitelist, kuota, dan cache Valkey.

        Browser tidak memanggil server MAGMA langsung.
        """
        ep, _ = match("GET", path)
        if ep.name != "wms":
            raise EndpointNotAllowed(f"{path} bukan layer peta")
        check_wms_params({k: str(v) for k, v in params.items()})
        import base64
        import hashlib

        from app.core.kv import get_kv
        kv = get_kv()  # decode_responses=True: gambar disimpan sebagai base64
        h = hashlib.sha256(cache_key(path, params).encode()).hexdigest()
        k_isi, k_tipe, k_segar = f"wmsimg:{h}", f"wmsimg:{h}:tipe", f"wmsimg:{h}:segar:{ttl_s}"
        now = self.clock()
        pipe = kv.pipeline()
        pipe.get(k_isi).get(k_tipe).ttl(k_isi).exists(k_segar)
        b64, tipe_lama, sisa_simpan, masih_segar = pipe.execute()
        lama = None
        if b64 and sisa_simpan >= 0:
            fetched_at = datetime.fromtimestamp(now - (WMS_IMAGE_RETENTION_S - sisa_simpan), tz=timezone.utc)
            lama = MagmaImage(base64.b64decode(b64), tipe_lama or "image/png", fetched_at, not masih_segar)
            if masih_segar:
                return lama
        if self.mode == "fixture":
            return MagmaImage(_PNG_KOSONG, "image/png", datetime.fromtimestamp(now, tz=timezone.utc))
        try:
            assert self.http is not None
            _jatah_peta(kv, self.clock())
            if self.quota:
                self.quota.acquire(ep.name, ep.priority)
            resp = self.http.get(self.base_url + path, params=params)
            if resp.status_code == 429:
                wait = _retry_after_s(resp.headers.get("Retry-After"), self.clock())
                if self.quota:
                    self.quota.block_until(self.clock() + wait)
                raise QuotaBlocked("MAGMA 429", wait)
            ctype = resp.headers.get("content-type", "").split(";")[0].strip()
            if resp.status_code >= 400 or not ctype.startswith("image/"):
                raise MagmaHTTPError(resp.status_code if resp.status_code >= 400 else 415,
                                     f"layer peta tidak mengembalikan gambar ({ctype or 'tanpa tipe'})")
        except (QuotaBlocked, httpx.HTTPError, MagmaHTTPError) as exc:
            if lama is not None:
                log.warning("WMS gambar gagal (%s); pakai cache lama", exc)
                return lama
            raise MagmaUnavailable(str(exc)) from exc
        pipe = kv.pipeline()
        pipe.set(k_isi, base64.b64encode(resp.content).decode(), ex=WMS_IMAGE_RETENTION_S)
        pipe.set(k_tipe, ctype, ex=WMS_IMAGE_RETENTION_S)
        pipe.set(k_segar, "1", ex=ttl_s)
        pipe.execute()
        return MagmaImage(resp.content, ctype, datetime.fromtimestamp(self.clock(), tz=timezone.utc))

    # ---------------- fixture ----------------
    def _fixture(self, name: str, groups: tuple[str, ...], params: dict[str, Any] | None) -> Any:
        assert self.fixtures_dir is not None
        candidates: list[Path] = []
        if groups:
            candidates.append(self.fixtures_dir / name / ("_".join(groups) + ".json"))
        if params and name == "my_location":
            lat, lng = float(params["lat"]), float(params["lng"])
            candidates.append(self.fixtures_dir / name / f"{lat:.3f}_{lng:.3f}.json")
        candidates.append(self.fixtures_dir / f"{name}.json")
        for p in candidates:
            if p.exists():
                return json.loads(p.read_text(encoding="utf-8"))
        raise MagmaHTTPError(404, f"fixture untuk {name} {groups} tidak ada")

    # ---------------- live ----------------
    def _live(self, ep, path: str, params: dict[str, Any] | None) -> Any:
        assert self.http is not None
        if self.quota:
            self.quota.acquire(ep.name, ep.priority)
        headers = {"Accept": "application/json"}
        if ep.token:
            assert self.tokens is not None
            headers["Authorization"] = f"Bearer {self.tokens.get()}"
        resp = self.http.request(ep.method, self.base_url + path, params=params, headers=headers)
        if resp.status_code in (401, 403) and ep.token:
            assert self.tokens is not None
            headers["Authorization"] = f"Bearer {self.tokens.on_unauthorized()}"
            if self.quota:
                self.quota.acquire(ep.name, ep.priority)
            resp = self.http.request(ep.method, self.base_url + path, params=params, headers=headers)
        if resp.status_code == 429:
            wait = _retry_after_s(resp.headers.get("Retry-After"), self.clock())
            if self.quota:
                self.quota.block_until(self.clock() + wait)
            raise QuotaBlocked("MAGMA 429", wait)
        if resp.status_code >= 400:
            raise MagmaHTTPError(resp.status_code, "permintaan ke MAGMA ditolak")
        ctype = resp.headers.get("content-type", "")
        if "json" in ctype:
            return resp.json()
        if "xml" in ctype or resp.text.lstrip().startswith("<?xml"):
            return {"xml": resp.text}
        raise MagmaHTTPError(415, f"tipe konten tak terduga: {ctype}")

    def login(self) -> tuple[str, int | None]:
        """Dipakai TokenManager. Kredensial hanya dari env server."""
        from app.core.config import get_settings

        st = get_settings()
        if not st.magma_app_id or not st.magma_secret_key:
            raise TokenUnavailable("MAGMA_APP_ID/MAGMA_SECRET_KEY belum diisi di server")
        match("POST", "/api/login/stakeholder")
        assert self.http is not None
        if self.quota:
            self.quota.acquire("login", 1)
        resp = self.http.post(self.base_url + "/api/login/stakeholder",
                              params={"app_id": st.magma_app_id.strip(),
                                      "secret_key": st.magma_secret_key.strip()})
        if resp.status_code == 429:
            raise TokenUnavailable("MAGMA: batas login tercapai, pakai token yang ada")
        if resp.status_code != 200:
            raise TokenUnavailable(f"login MAGMA gagal ({resp.status_code})")
        body = resp.json()
        return body["token"], body.get("days_remaining")


class MagmaHTTPError(RuntimeError):
    def __init__(self, status: int, detail: str):
        super().__init__(f"MAGMA HTTP {status}: {detail}")
        self.status = status


def _retry_after_s(value: str | None, now_epoch: float) -> float:
    if not value:
        return 60.0
    try:
        return max(1.0, float(value))
    except ValueError:
        try:
            return max(1.0, parsedate_to_datetime(value).timestamp() - now_epoch)
        except (TypeError, ValueError):
            return 60.0


# ---------------- pabrik singleton ----------------
_client: MagmaClient | None = None


def get_client() -> MagmaClient:
    global _client
    if _client is None:
        from app.core.config import get_settings
        from app.core.kv import get_kv
        from app.magma.token import DbTokenStore

        st = get_settings()
        kv = get_kv()
        quota = QuotaGuard(kv, st.magma_per_minute, st.magma_daily_soft_limit)
        c = MagmaClient(mode=st.magma_mode, base_url=st.magma_base_url.rstrip("/"), cache=DbCacheStore(),
                        quota=quota, fixtures_dir=st.fixtures_dir)
        if st.magma_mode == "live":
            c.http = httpx.Client(timeout=st.magma_timeout_s, headers={"User-Agent": "GethokTular/1.0"})
            c.tokens = TokenManager(DbTokenStore(), c.login, kv)
        _client = c
    return _client


def set_client(c: MagmaClient | None) -> None:
    global _client
    _client = c


__all__ = ["MagmaClient", "MagmaResult", "MagmaUnavailable", "EndpointNotAllowed", "get_client", "set_client"]
