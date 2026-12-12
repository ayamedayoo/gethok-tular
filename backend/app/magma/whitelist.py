"""Whitelist endpoint MAGMA (PRD Lampiran A).

Path di luar daftar ini dilempar error di kode, tidak pernah dikirim ke server MAGMA.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


class EndpointNotAllowed(ValueError):
    pass


@dataclass(frozen=True)
class Endpoint:
    name: str          # dipakai juga sebagai nama file fixture
    method: str
    pattern: str       # {param} = satu segmen path
    token: bool        # butuh Bearer
    priority: int      # 1 = tinggi (tetap jalan saat kuota hampir habis), 2 = biasa

    @property
    def regex(self) -> re.Pattern[str]:
        rx = re.sub(r"\{[a-zA-Z_]+\}", r"([^/]+)", self.pattern)
        return re.compile("^" + rx + "$")


ENDPOINTS: tuple[Endpoint, ...] = (
    Endpoint("login", "POST", "/api/login/stakeholder", False, 1),
    Endpoint("press_release", "GET", "/api/v2/press-release", True, 2),
    Endpoint("press_release_detail", "GET", "/api/v2/press-release/{route}", True, 2),
    Endpoint("volcano_list", "GET", "/api/v2/volcano/list", True, 1),
    Endpoint("volcano_status", "GET", "/api/v2/volcano/list/status", True, 2),
    Endpoint("volcano_status_date", "GET", "/api/v2/volcano/list/status-date", True, 1),
    Endpoint("home_esdm", "GET", "/api/v2/home/esdm", True, 2),
    Endpoint("var_filter", "GET", "/api/v2/volcano/var/filter", True, 2),
    Endpoint("var_latest", "GET", "/api/v2/volcano/var", True, 1),
    Endpoint("var_code", "GET", "/api/v2/volcano/var/{code}", True, 2),
    Endpoint("var_notice", "GET", "/api/v2/volcano/var/{code}/{noticenumber}", True, 2),
    Endpoint("ven_latest", "GET", "/api/v2/volcano/ven/latest", True, 1),
    Endpoint("ven_filter", "GET", "/api/v2/volcano/ven/filter", True, 2),
    Endpoint("ven_list", "GET", "/api/v2/volcano/ven", True, 2),
    Endpoint("ven_detail", "GET", "/api/v2/volcano/ven/{id}", True, 2),
    Endpoint("vona_latest", "GET", "/api/v2/volcano/vona/latest", True, 1),
    Endpoint("vona_filter", "GET", "/api/v2/volcano/vona/filter", True, 2),
    Endpoint("vona_list", "GET", "/api/v2/volcano/vona", True, 2),
    Endpoint("vona_detail", "GET", "/api/v2/volcano/vona/{uuid}", True, 2),
    Endpoint("visual_list", "GET", "/api/v2/volcano/visual", True, 2),
    Endpoint("visual_detail", "GET", "/api/v2/volcano/visual/{id}/detail", True, 2),
    Endpoint("helicorder_list", "GET", "/api/v2/volcano/helicorder", True, 2),
    Endpoint("helicorder_detail", "GET", "/api/v2/volcano/helicorder/{scnl}/detail", True, 2),
    Endpoint("gm_latest", "GET", "/api/v2/ground-movement/latest", True, 1),
    Endpoint("gm_list", "GET", "/api/v2/ground-movement", True, 2),
    Endpoint("gm_detail", "GET", "/api/v2/ground-movement/{id}", True, 2),
    Endpoint("eq_latest", "GET", "/api/v2/earthquake-tsunami/latest", True, 1),
    Endpoint("eq_list", "GET", "/api/v2/earthquake-tsunami", True, 2),
    Endpoint("eq_detail", "GET", "/api/v2/earthquake-tsunami/{id}", True, 2),
    Endpoint("rektek", "GET", "/api/v2/geohazard-dashboard/rektek", True, 2),
    Endpoint("statistics", "GET", "/api/v2/geohazard-dashboard/statistics", True, 2),
    Endpoint("provinces", "GET", "/api/v2/area/provinces", True, 2),
    Endpoint("cities", "GET", "/api/v2/area/provinces/{province_id}/cities", True, 2),
    Endpoint("districts", "GET", "/api/v2/area/cities/{city_id}/districts", True, 2),
    Endpoint("my_location", "GET", "/api/public/geohazard/my-location", False, 1),
    Endpoint("wms", "GET", "/api/public/geohazard/map-layer/wms", False, 2),
    Endpoint("wms_layers", "GET", "/api/public/geohazard/map-layer/layers", False, 2),
    Endpoint("cap_vona_latest", "GET", "/api/public/cap/vona/latest/{smithsonianId}", False, 2),
    Endpoint("cap_vona", "GET", "/api/public/cap/vona/{noticeNumber}", False, 2),
    Endpoint("cap_ven", "GET", "/api/public/cap/ven/{uuid}", False, 2),
    Endpoint("cap_feed", "GET", "/api/public/cap/feed", False, 1),
)

# Layer WMS resmi (jawaban panitia 11 Des 2026, PRD 9.4)
WMS_LAYERS_STATIC = {
    "KRB_GA_2023_KSP", "ga_rek", "zkgt_indonesia", "krb_gempa_bumi_indonesia",
    "krb_tsunami_indonesia", "peta_potensi_tsunami_indonesia",
}
_PRAKIRAAN = re.compile(r"^prakiraan_20\d{2}_(?:[1-9]|1[0-2])$")
WMS_REQUESTS = {"GetMap", "GetFeatureInfo", "GetLegendGraphic"}

# urutan pencocokan: pola literal didahulukan (mis. /var/filter sebelum /var/{code})
_ORDERED = sorted(ENDPOINTS, key=lambda e: (e.pattern.count("{"), -len(e.pattern)))


def match(method: str, path: str) -> tuple[Endpoint, tuple[str, ...]]:
    for ep in _ORDERED:
        if ep.method != method.upper():
            continue
        m = ep.regex.match(path)
        if m:
            return ep, m.groups()
    raise EndpointNotAllowed(f"{method} {path} tidak ada di whitelist MAGMA")


def check_wms_params(params: dict[str, str]) -> None:
    req = params.get("request") or params.get("REQUEST")
    if req not in WMS_REQUESTS:
        raise EndpointNotAllowed(f"WMS request {req!r} tidak diizinkan")
    layers = ",".join(params.get(k) or "" for k in ("layers", "LAYERS", "layer", "query_layers", "QUERY_LAYERS"))
    for full in filter(None, layers.split(",")):
        ws, _, name = full.partition(":")
        if ws != "pmbgi" or not (name in WMS_LAYERS_STATIC or _PRAKIRAAN.match(name)):
            raise EndpointNotAllowed(f"Layer WMS {full!r} di luar daftar resmi")
