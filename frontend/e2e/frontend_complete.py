"""Uji fitur frontend mode contoh, termasuk dekode QR asli dan ukuran desktop/HP. ESDM selalu diblokir."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get("UI_BASE_URL", "http://127.0.0.1:5173")
OUT = Path(os.environ.get("UI_ARTIFACT_DIR", str(Path(tempfile.gettempdir()) / "gethok-frontend-complete")))
assert urlsplit(BASE).hostname in ("127.0.0.1", "localhost")
OUT.mkdir(parents=True, exist_ok=True)
qr = OUT / "kode-keaslian.png"
subprocess.run(["node", "--input-type=module", "-e", "import QRCode from 'qrcode'; await QRCode.toFile(process.argv[1], 'A1F3', {width:320});", str(qr)],
               cwd=Path(__file__).resolve().parents[1], check=True)

with sync_playwright() as p:
    launch = {"headless": True}
    if os.environ.get("UI_BROWSER_PATH"):
        launch["executable_path"] = os.environ["UI_BROWSER_PATH"]
    browser = p.chromium.launch(**launch)
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, service_workers="block")
    context.route("**/*", lambda route: route.abort() if (urlsplit(route.request.url).hostname or "").endswith("esdm.go.id") else route.continue_())
    context.add_init_script("localStorage.setItem('gt-tur-warga','1'); localStorage.setItem('gt-tur-petugas','1')")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(BASE + "/masuk")
    page.get_by_label("Nama pengguna").fill("admin")
    page.get_by_label("Kata sandi", exact=True).fill("latihan")
    page.get_by_role("button", name="Masuk", exact=True).click()
    page.wait_for_url("**/ops")
    page.goto(BASE + "/ops/simulasi")
    page.get_by_role("button", name="Aktifkan simulasi", exact=True).click()
    page.get_by_role("button", name="Hentikan latihan", exact=True).wait_for()
    page.goto(BASE + "/ops/posko")
    page.get_by_text("Tanpa kode", exact=True).click()
    page.get_by_label("Nama kepala keluarga", exact=True).fill("Keluarga Uji Manual")
    page.get_by_label("Jumlah anggota keluarga", exact=True).fill("4")
    page.get_by_label("Balita", exact=True).fill("1")
    page.get_by_role("button", name="Catat check-in", exact=True).click()
    page.get_by_text("Kedatangan manual tersimpan. Okupansi pengungsian diperbarui.", exact=True).wait_for()
    expect(page.get_by_text("Keluarga Uji Manual", exact=True)).to_be_visible()
    page.goto(BASE + "/ops/logistik")
    page.get_by_label("Pengungsian", exact=True).select_option("wukirsari")
    page.get_by_label("Periode kebutuhan", exact=True).select_option("7")
    expect(page.get_by_role("row").filter(has_text="Popok bayi").get_by_text("42", exact=True)).to_be_visible()
    with page.expect_download() as download:
        page.get_by_role("button", name="Ekspor CSV", exact=True).click()
    download.value.save_as(OUT / "logistik.csv")
    assert '"Popok bayi","42","buah"' in (OUT / "logistik.csv").read_text(encoding="utf-8-sig")
    page.goto(BASE + "/cek")
    page.get_by_label("Gambar QR", exact=True).set_input_files(qr)
    expect(page.get_by_text("Pesan ini benar dikirim Gethok Tular", exact=False)).to_be_visible()
    expect(page.get_by_label("Teks pesan atau kode keaslian", exact=True)).to_have_value("A1F3")
    page.goto(BASE + "/gunung/SMR")
    expect(page.get_by_text("Gerak abu pada laporan", exact=True)).to_be_visible()
    expect(page.locator(".ash-direction strong")).to_have_text("Barat daya")
    expect(page.locator(".vona-marker")).to_have_count(1, timeout=30000)
    page.goto(BASE + "/ops")
    expect(page.locator(".op-marker.vehicle")).to_have_count(2, timeout=30000)
    filters = page.get_by_label("Lapisan peta koordinasi", exact=True)
    filters.get_by_role("button", name=re.compile("Kendaraan")).click()
    expect(page.locator(".op-marker.vehicle")).to_have_count(0)
    filters.get_by_role("button", name=re.compile("Kendaraan")).click()
    expect(page.locator(".op-marker.vehicle")).to_have_count(2)
    expect(page.get_by_text("Posisi belum tersedia", exact=True)).to_be_visible()
    page.locator(".op-marker.vehicle").first.click()
    expect(page.locator(".operation-popup")).to_contain_text("bukan pelacakan GPS")
    checks, accessibility = [], []
    for width in (360, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        for path in ("/ops", "/ops/posko", "/ops/logistik", "/cek", "/gunung/SMR"):
            page.goto(BASE + path)
            page.wait_for_timeout(1000)
            if path == "/ops":
                expect(page.locator(".op-marker.vehicle")).to_have_count(2, timeout=30000)
            if path == "/ops/posko":
                page.get_by_text("Tanpa kode", exact=True).click()
            if page.evaluate("document.documentElement.scrollWidth") > width:
                page.screenshot(path=str(OUT / "overflow.png"), full_page=True)
                print(json.dumps(page.evaluate("""[...document.querySelectorAll('body *')].filter(el=>el.getBoundingClientRect().right>innerWidth+1 && el.getBoundingClientRect().width>0).map(el=>({tag:el.tagName,classes:el.className,width:el.getBoundingClientRect().width,right:el.getBoundingClientRect().right})).slice(-15)""")))
                raise AssertionError((path, width))
            assert "NaN" not in page.inner_text("body"), path
            page.screenshot(path=str(OUT / f"{path.strip('/').replace('/', '-')}-{width}.png"), full_page=True)
            if os.environ.get("UI_AXE_PATH"):
                page.add_script_tag(path=os.environ["UI_AXE_PATH"])
                violations = page.evaluate("""async () => (await axe.run(document, {runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>({id:v.id, impact:v.impact, nodes:v.nodes.map(n=>n.target)}))""")
                accessibility.append({"path": path, "width": width, "violations": violations})
            checks.append({"path": path, "width": width})
    (OUT / "accessibility.json").write_text(json.dumps(accessibility, indent=2), encoding="utf-8")
    assert all(not item["violations"] for item in accessibility), accessibility
    assert not errors, errors
    print(json.dumps({"result": "passed", "checks": checks, "javascript_errors": errors, "artifacts": str(OUT)}))
    browser.close()
