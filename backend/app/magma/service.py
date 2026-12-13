"""Akses data MAGMA tingkat tinggi. Tidak ada logika turunan: level dan teks diteruskan apa adanya."""
from __future__ import annotations

import re
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from app.core.envelope import STALE_AFTER_S, attribution
from app.magma.client import MagmaClient, MagmaResult

# TTL cache per endpoint (detik), selaras jadwal polling PRD 9.2
TTL = {
    "volcano_list": 86400, "volcano_status_date": 300, "var_latest": 600, "var_code": 600, "var_notice": 86400,
    "ven_latest": 120, "vona_latest": 120, "eq_latest": 120, "gm_latest": 300, "press_release": 1800,
    "rektek": 1800, "statistics": 1800, "area": 7 * 86400, "my_location": 86400, "cap_feed": 60,
}


def norm_name(name: str | None) -> str:
    """'Lewotobi Laki-laki' / 'LEWOTOBI LAKI LAKI' -> 'LEWOTOBI LAKI LAKI'."""
    return re.sub(r"[^A-Z0-9]+", " ", (name or "").upper()).strip()


@dataclass
class Fetched:
    data: Any
    fetched_at: datetime
    source_updated_at: datetime | None
    stale: bool

    def attribution(self, *, stale_after_s: int = STALE_AFTER_S) -> dict[str, Any]:
        attr = attribution(self.fetched_at, self.source_updated_at, stale_after_s=stale_after_s)
        attr["stale"] = attr["stale"] or self.stale
        return attr


def _f(r: MagmaResult, data: Any = None) -> Fetched:
    return Fetched(r.payload if data is None else data, r.fetched_at, r.source_updated_at, r.stale)


class MagmaService:
    def __init__(self, client: MagmaClient):
        self.c = client

    # ---------- gunung api (F02) ----------
    def volcanoes(self) -> Fetched:
        lst = self.c.get("/api/v2/volcano/list", ttl_s=TTL["volcano_list"])
        sd = self.c.get("/api/v2/volcano/list/status-date", ttl_s=TTL["volcano_status_date"])
        level_by_name: dict[str, dict] = {}
        for grp in sd.payload.get("latest", []):
            for g in grp.get("daftar_gunungapi", []):
                level_by_name[norm_name(g["name"])] = {"level": grp["level"], "status": grp["status"],
                                                       "since": g.get("date")}
        out = []
        for v in lst.payload:
            lvl = level_by_name.get(norm_name(v["ga_nama_gapi"]))
            out.append({
                "code": v["ga_code"], "name": v["ga_nama_gapi"], "smithsonian_id": v.get("smithsonian_id"),
                "province": v.get("ga_prov_gapi"), "regency": v.get("ga_kab_gapi"),
                "lat": v["ga_lat_gapi"], "lng": v["ga_lon_gapi"], "elevation_m": v.get("ga_elev_gapi"),
                "level": lvl["level"] if lvl else None,
                "status_text": lvl["status"] if lvl else None,       # verbatim, mis. "Level III (Siaga)"
                "level_since": lvl["since"] if lvl else None,
                "has_vona": v.get("has_vona"),
                "magma_url": "https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas",
            })
        out.sort(key=lambda x: (-(x["level"] or 0), x["name"]))
        return Fetched(out, sd.fetched_at, sd.source_updated_at, lst.stale or sd.stale)

    def var_latest_all(self) -> Fetched:
        return _f(self.c.get("/api/v2/volcano/var", ttl_s=TTL["var_latest"]))

    def var_latest_for(self, code: str) -> Fetched:
        reports = self.var_latest_all()
        item = next((report for report in reports.data if report["gunung_api"]["code"] == code), None)
        return replace(reports, data=item)

    def ven_latest(self) -> Fetched:
        return _f(self.c.get("/api/v2/volcano/ven/latest", ttl_s=TTL["ven_latest"]))

    def vona_latest(self) -> Fetched:
        return _f(self.c.get("/api/v2/volcano/vona/latest", ttl_s=TTL["vona_latest"]))

    def eq_latest(self) -> Fetched:
        return _f(self.c.get("/api/v2/earthquake-tsunami/latest", ttl_s=TTL["eq_latest"]))

    def gm_latest(self) -> Fetched:
        return _f(self.c.get("/api/v2/ground-movement/latest", ttl_s=TTL["gm_latest"]))

    def press_releases(self) -> Fetched:
        return _f(self.c.get("/api/v2/press-release", {"page": 1, "limit": 10}, ttl_s=TTL["press_release"]))

    def rektek(self) -> Fetched:
        return _f(self.c.get("/api/v2/geohazard-dashboard/rektek", ttl_s=TTL["rektek"]))

    def statistics(self, period: int = 1) -> Fetched:
        return _f(self.c.get("/api/v2/geohazard-dashboard/statistics", {"period": period}, ttl_s=TTL["statistics"]))

    # ---------- wilayah (F03/F05) ----------
    def provinces(self) -> Fetched:
        return _f(self.c.get("/api/v2/area/provinces", ttl_s=TTL["area"]))

    def cities(self, province_id: str) -> Fetched:
        return _f(self.c.get(f"/api/v2/area/provinces/{province_id}/cities", ttl_s=TTL["area"]))

    def districts(self, city_id: str) -> Fetched:
        return _f(self.c.get(f"/api/v2/area/cities/{city_id}/districts", ttl_s=TTL["area"]))

    # ---------- lokasi (F03) ----------
    def my_location(self, lat: float, lng: float) -> Fetched:
        """Koordinat dibulatkan 3 desimal (±100 m) sebelum dipanggil dan menjadi kunci cache 24 jam."""
        lat_r, lng_r = round(lat, 3), round(lng, 3)
        r = self.c.get("/api/public/geohazard/my-location", {"lat": f"{lat_r:.3f}", "lng": f"{lng_r:.3f}"},
                       ttl_s=TTL["my_location"])
        return _f(r, r.payload.get("data") if isinstance(r.payload, dict) else None)


def strip_html(text: str | None) -> str:
    """Untuk push/mesh saja; halaman detail menampilkan teks asli."""
    if not text:
        return ""
    t = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    t = re.sub(r"<\s*(br|/p|/li|/div)\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = (t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
         .replace("&quot;", '"'))
    return re.sub(r"\n\s*\n+", "\n", t).strip()
