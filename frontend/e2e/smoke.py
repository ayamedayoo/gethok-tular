"""Uji browser terhadap backend fixture sungguhan. Semua domain ESDM diblokir."""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("UI_BASE_URL", "http://127.0.0.1:5174")
API = os.environ.get("UI_API_URL", "http://127.0.0.1:8001")
OUT = Path(os.environ.get("UI_ARTIFACT_DIR", str(Path(tempfile.gettempdir()) / "gethok-ui-artifacts")))
assert urlsplit(BASE).hostname in ("127.0.0.1", "localhost")
assert urlsplit(API).hostname in ("127.0.0.1", "localhost")
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    launch = {"headless": True}
    if os.environ.get("UI_BROWSER_PATH"):
        launch["executable_path"] = os.environ["UI_BROWSER_PATH"]
    browser = p.chromium.launch(**launch)
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, service_workers="block")
    blocked, errors = [], []

    def intercept(route):
        host = urlsplit(route.request.url).hostname or ""
        if host == "esdm.go.id" or host.endswith(".esdm.go.id"):
            blocked.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    context.route("**/*", intercept)
    # Tur pengenalan terbuka sendiri pada kunjungan pertama dan menutup layar; uji ini bukan uji tur.
    context.add_init_script("localStorage.setItem('gt-tur-warga', '1'); localStorage.setItem('gt-tur-petugas', '1')")
    page = context.new_page()
    refreshes = []
    page.on("request", lambda request: refreshes.append(1) if request.url.endswith("/api/auth/refresh") else None)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(BASE + "/masuk")
    page.get_by_label("Nama pengguna").fill("admin")
    page.get_by_label("Kata sandi", exact=True).fill("demo-password-untuk-test")
    with page.expect_response(lambda r: r.url.endswith("/api/auth/login")) as response:
        page.get_by_role("button", name="Masuk", exact=True).click()
    token = response.value.json()["access_token"]
    api = p.request.new_context(base_url=API, extra_http_headers={"Authorization": "Bearer " + token})
    page.wait_for_url("**/ops")
    # Satu muat ulang memeriksa cookie httpOnly. Selanjutnya gunakan tautan aplikasi.
    page.reload(wait_until="domcontentloaded")
    expect(page.get_by_role("heading", name="Ringkasan wilayah", exact=True)).to_be_visible()

    def go(path):
        links = page.locator(f'a[href="{path}"]:visible')
        if links.count():
            links.first.click()
        else:
            page.goto(BASE + path, wait_until="domcontentloaded")
        page.wait_for_url(BASE + path)

    def get(path):
        response = api.get(path)
        assert response.ok, (path, response.status, response.text())
        return response.json()["data"]

    go("/ops/simulasi")
    page.get_by_label("Skenario").select_option("merapi_naik_awas")
    page.get_by_role("button", name="Aktifkan simulasi", exact=True).click()
    page.get_by_role("button", name="Hentikan latihan", exact=True).wait_for()
    before = get("/api/ops/evac-progress?volcano_code=MER")
    go("/ops/zona")
    page.get_by_role("button", name="Setujui zona", exact=True).click()
    page.get_by_role("link", name="Lihat absen evakuasi").wait_for()
    progress = get("/api/ops/evac-progress?volcano_code=MER")
    assert progress["episode"]["id"] != before["episode"]["id"]
    total = progress["totals"]["households"]
    safe = progress["totals"]["safe_households"]
    homes = get(f"/api/ops/evac-progress/{progress['episode']['id']}/households?status=belum")
    assert len(homes) >= 2
    home = homes[0]
    shelter = next(s for s in get("/api/public/shelters") if not s["in_zone"] and s["remaining"] >= home["members"] + 4)
    go("/ops/posko")
    page.get_by_label("Pengungsian", exact=True).select_option(shelter["id"])
    page.get_by_label("Kode kartu keluarga").fill(home["code"])
    page.get_by_role("button", name="Catat check-in", exact=True).click()
    page.get_by_text("Check-in tersimpan. Progres Absen evakuasi diperbarui.", exact=True).wait_for()
    go("/ops/absen")
    expect(page.get_by_text(f"{safe + 1} / {total} KK aman", exact=True).first).to_be_visible()
    dusun = homes[1]["dusun"]
    # Penanda peta juga memakai nama dusun. Tombol daftar mempunyai status aria-pressed.
    page.locator('button[aria-pressed="false"]').filter(has=page.get_by_text(dusun, exact=True)).click()
    expect(page.get_by_role("heading", name=f"Keluarga belum aman · {dusun}", exact=True)).to_be_visible()
    page.get_by_role("button", name="Tandai mengungsi mandiri", exact=True).first.click()
    expect(page.get_by_text(f"{safe + 2} / {total} KK aman", exact=True).first).to_be_visible()
    with page.expect_download() as download:
        page.get_by_role("button", name="Unduh laporan", exact=True).click()
    report = OUT / "laporan.md"
    download.value.save_as(report)
    content = report.read_text(encoding="utf-8")
    assert progress["episode"]["recommendation_text"] in content
    assert all(h["head_name"] not in content and h["code"] not in content for h in homes)

    # Kedatangan tanpa kode: dihitung pada okupansi, bukan sebagai KK terdaftar yang aman.
    go("/ops/posko")
    page.get_by_label("Pengungsian", exact=True).select_option(shelter["id"])
    occupied = next(s for s in get("/api/public/shelters") if s["id"] == shelter["id"])["occupied"]
    initial_needs = get(f"/api/ops/recovery/needs?days=7&shelter_id={shelter['id']}")
    initial_diapers = next(it["jumlah"] for it in initial_needs["shelters"][0]["items"] if it["key"] == "popok")
    diapers = initial_diapers + 42
    page.get_by_text("Tanpa kode", exact=True).click()
    page.get_by_label("Nama kepala keluarga", exact=True).fill("Keluarga Uji Manual")
    page.get_by_label("Jumlah anggota keluarga", exact=True).fill("4")
    page.get_by_label("Balita", exact=True).fill("1")
    with page.expect_response(lambda r: r.url.endswith("/api/ops/checkins") and r.request.method == "POST") as response:
        page.get_by_role("button", name="Catat check-in", exact=True).click()
    assert response.value.ok, response.value.text()
    manual = response.value.json()["data"]
    assert manual["household_code"] is None and manual["people"] == 4
    page.get_by_text("Kedatangan manual tersimpan. Okupansi pengungsian diperbarui.", exact=True).wait_for()
    assert next(s for s in get("/api/public/shelters") if s["id"] == shelter["id"])["occupied"] == occupied + 4
    assert get("/api/ops/evac-progress?volcano_code=MER")["totals"]["safe_households"] == safe + 2

    go("/ops/logistik")
    page.get_by_label("Pengungsian", exact=True).select_option(shelter["id"])
    page.get_by_label("Periode kebutuhan", exact=True).select_option("7")
    expect(page.get_by_role("row").filter(has_text="Popok bayi").get_by_text(f"{diapers:,}".replace(",", "."), exact=True)).to_be_visible()
    with page.expect_download() as download:
        page.get_by_role("button", name="Ekspor CSV", exact=True).click()
    supplies = OUT / "logistik-7-hari.csv"
    download.value.save_as(supplies)
    csv = supplies.read_text(encoding="utf-8-sig")
    assert f'"Popok bayi","{diapers}","buah"' in csv
    assert '"Selimut / tikar"' in csv and "Keluarga Uji Manual" not in csv
    go("/ops/posko")
    page.get_by_text("Keluarga Uji Manual", exact=True).locator("..").get_by_role("button", name="Check-out", exact=True).click()
    expect(page.get_by_text("Keluarga Uji Manual", exact=True)).to_have_count(0)

    # Gambar QR benar-benar didekode lalu dikirim ke endpoint verifikasi backend.
    code = get("/api/public/sim/alerts?limit=1")[0]["short_code"]
    go("/cek")
    # Pola QR untuk 1C59463A pernah gagal pada pembacaan standar.
    for qr_code, filename in (("1C59463A", "kode-qr-regresi.png"), (code.upper(), "kode-keaslian.png")):
        qr = OUT / filename
        subprocess.run(["node", "--input-type=module", "-e",
                        "import QRCode from 'qrcode'; await QRCode.toFile(process.argv[1], process.argv[2], {width:320});",
                        str(qr), qr_code], cwd=Path(__file__).resolve().parents[1], check=True)
        with page.expect_response(lambda r: r.url.endswith("/api/public/verify")) as response:
            page.get_by_label("Gambar QR", exact=True).set_input_files(qr)
        assert response.value.ok, response.value.text()
        assert response.value.request.post_data_json["code"] == qr_code
        expect(page.get_by_label("Teks pesan atau kode keaslian", exact=True)).to_have_value(qr_code)
    assert response.value.json()["data"]["result"] in ("asli", "match")

    go("/ops/jemput")
    with page.expect_response(lambda r: r.url.endswith("/api/ops/pickups/plan"), timeout=45000) as response:
        page.get_by_role("button", name=re.compile("Susun rencana")).click()
    assert response.value.ok, response.value.text()
    plan = response.value.json()["data"]
    expect(page.get_by_text("Waktu perjalanan:", exact=False)).to_be_visible(timeout=15000)
    if plan["vehicles"]:
        first_stop = plan["vehicles"][0]["stops"][0]
        expect(page.get_by_text(first_stop["household_code"], exact=False).first).to_be_visible()

    go("/ops/kentongan")
    expect(page.get_by_label("Kabar yang diteruskan")).to_be_visible()
    expect(page.get_by_role("button", name="Umumkan ke kentongan")).to_be_disabled(timeout=15000)
    expect(page.get_by_text("Belum ada node terdaftar.", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="Salin naskah")).to_be_enabled(timeout=15000)
    go("/langganan")
    expect(page.get_by_text(re.compile("gt-sim-")).first).to_be_visible()
    go("/rute?lat=-7.584&lng=110.458")
    # Valhalla tidak dipasang pada server uji; kegagalan harus terlihat, tanpa rute palsu.
    expect(page.get_by_text(re.compile("ikuti arahan petugas", re.I)).first).to_be_visible(timeout=15000)

    paths = ["/", "/gunung/MER", "/kabar", "/lokasi", "/langganan", "/cek", "/keluarga", "/belajar", "/dampak",
             "/ops", "/ops/zona", "/ops/absen", "/ops/jalan", "/ops/posko", "/ops/kentongan", "/ops/jemput",
             "/ops/logistik", "/ops/kerusakan", "/ops/gladi"]
    for width in [360, 1440]:
        page.set_viewport_size({"width": width, "height": 900})
        for path in paths:
            go(path)
            page.locator("h1").first.wait_for()
            page.wait_for_timeout(700)
            assert page.evaluate("document.documentElement.scrollWidth") <= width, (width, path)
            assert "NaN" not in page.inner_text("body"), path
            name = path.strip("/").replace("/", "-") or "beranda"
            page.screenshot(path=str(OUT / f"{name}-{width}.png"), full_page=True)
    go("/ops/simulasi")
    page.get_by_role("button", name="Hentikan latihan", exact=True).click()
    page.get_by_role("button", name="Aktifkan simulasi", exact=True).wait_for()
    expect(page.get_by_test_id("simulation-watermark")).to_have_count(0)
    assert get("/api/ops/checkins") == []
    assert not errors, errors
    assert len(refreshes) < 30, "Navigasi uji tidak boleh membanjiri endpoint pemulihan sesi."
    print(json.dumps({"result": "passed", "screenshots": len(paths) * 2, "blocked_esdm": len(blocked),
                      "households": total, "safe_after": safe + 2, "session_restores": len(refreshes),
                      "javascript_errors": errors}))
    browser.close()
