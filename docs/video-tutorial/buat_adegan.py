"""Bangun index.html dan adegan HyperFrames untuk video tutorial Gethok Tular."""
from pathlib import Path

P = Path(r"D:/Lomba/MAGMA-API-Hackathon-2026/video-tutorial/proyek")
(P / "compositions").mkdir(parents=True, exist_ok=True)

GAYA = """
  #root { position: absolute; inset: 0; overflow: hidden; background: #202835; font-family: 'Outfit', sans-serif; color: #fff; }
  .latar { position: absolute; inset: 0; background: radial-gradient(1200px 800px at 78% 40%, #343e4d 0%, #202835 62%); }
  .teks { position: absolute; left: 150px; top: 250px; width: 860px; }
  .nomor { display: inline-flex; align-items: center; justify-content: center; width: 84px; height: 84px; border-radius: 50%; background: #e64e1e; color: #ffffff; font-size: 46px; font-weight: 800; }
  .judul { margin-top: 28px; font-size: 72px; line-height: 1.04; font-weight: 800; letter-spacing: -0.02em; }
  .sub { margin-top: 24px; font-size: 34px; line-height: 1.35; color: rgba(255,255,255,0.82); font-weight: 400; }
  .hp { position: absolute; width: 404px; height: 874px; border-radius: 58px; background: #05090c; padding: 14px; box-shadow: 0 40px 90px rgba(0,0,0,0.55), inset 0 0 0 2px #2a3b47; }
  .hp .layar { position: relative; width: 100%; height: 100%; border-radius: 45px; overflow: hidden; background: #f7f6f2; }
  .hp img { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; object-position: top; }
  .chip { position: absolute; padding: 16px 24px; border-radius: 18px; background: #fff; color: #202835; font-size: 28px; font-weight: 700; box-shadow: 0 18px 40px rgba(0,0,0,0.35); }
  .chip b { color: #0b5563; }
  .pc { position: absolute; border-radius: 18px; overflow: hidden; background: #f7f6f2; box-shadow: 0 40px 90px rgba(0,0,0,0.55); }
  .pc .bilah { height: 40px; background: #1d2b35; display: flex; align-items: center; gap: 10px; padding-left: 18px; }
  .pc .bilah i { width: 13px; height: 13px; border-radius: 50%; background: #3d4f5c; display: block; }
  .pc .isi { position: relative; overflow: hidden; }
  .pc .isi img { position: absolute; left: 0; top: 0; width: 100%; }
  .kredit { position: absolute; right: 120px; bottom: 70px; font-size: 20px; color: rgba(255,255,255,0.7); }
"""

FONT = ""  # Outfit dibundel HyperFrames


def adegan(cid: str, durasi: float, isi: str, skrip: str) -> None:
    html = f"""<template>
  <style>{GAYA}</style>
  <div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">
{isi}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{skrip}
    window.__timelines["{cid}"] = tl;
  </script>
</template>
"""
    (P / "compositions" / f"{cid}.html").write_text(html, encoding="utf-8")


def hp(id_, src, left, top, start, dur, extra=""):
    return (f'    <div id="{id_}" class="hp clip" data-start="{start}" data-duration="{dur}" '
            f'style="left:{left}px; top:{top}px;{extra}"><div class="layar">'
            f'<img id="{id_}-img" src="assets/{src}" alt=""></div></div>')


def masuk(sel, t, dari="y: 60, opacity: 0", ke="y: 0, opacity: 1", d=0.7, ease="power3.out"):
    return f'    tl.fromTo("{sel}", {{ {dari} }}, {{ {ke}, duration: {d}, ease: "{ease}" }}, {t});'


def keluar(sel, t, d=0.4):
    return f'    tl.to("{sel}", {{ opacity: 0, duration: {d}, ease: "power2.in" }}, {t});'


ADEGAN = []

# ---------- 1. pembuka ----------
d = 7
ADEGAN.append(("pembuka", d))
adegan("pembuka", d, f"""
    <div id="pb-lukisan" class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:-40px; background:url(assets/merapi-raden-saleh-1865.jpg) center/cover;"></div>
    <div class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:0; background:linear-gradient(90deg, rgba(32,40,53,0.92) 0%, rgba(32,40,53,0.55) 55%, rgba(32,40,53,0.25) 100%);"></div>
    <div id="pb-t1" class="clip" data-start="0" data-duration="4.4" style="position:absolute; left:150px; top:360px; font-size:92px; font-weight:800; letter-spacing:-0.02em;">Merapi naik status.</div>
    <div id="pb-t2" class="clip" data-start="0" data-duration="4.4" style="position:absolute; left:150px; top:480px; width:1100px; font-size:56px; font-weight:400; color:rgba(255,255,255,0.88);">Apa yang harus warga lakukan?</div>
    <div id="pb-merek" class="clip" data-start="4.4" data-duration="{d - 4.4}" style="position:absolute; left:150px; top:380px;">
      <div style="display:flex; align-items:center; gap:36px;">
        <img src="assets/mark-terang.png" alt="" style="width:150px; height:150px; object-fit:contain;">
        <div style="font-size:120px; font-weight:800; letter-spacing:-0.03em;">Gethok Tular</div>
      </div>
      <div style="margin-top:12px; font-size:44px; color:#e64e1e; font-weight:700;">Cara memakai, dalam satu menit</div>
    </div>
    <div class="kredit clip" data-start="0" data-duration="{d}">Lukisan: Raden Saleh, Merapi (1865), domain publik</div>
""", "\n".join([
    '    tl.fromTo("#pb-lukisan", { scale: 1.0 }, { scale: 1.08, duration: 7, ease: "none" }, 0);',
    masuk("#pb-t1", 0.4),
    masuk("#pb-t2", 1.6),
    keluar("#pb-t1, #pb-t2", 3.9),
    masuk("#pb-merek", 4.5, "y: 40, opacity: 0, filter: 'blur(8px)'", "y: 0, opacity: 1, filter: 'blur(0px)'", 0.8),
]))

# ---------- 2. status gunung ----------
d = 11
ADEGAN.append(("status", d))
adegan("status", d, f"""
    <div class="latar"></div>
    <div id="st-teks" class="teks clip" data-start="0" data-duration="{d}">
      <span class="nomor">1</span>
      <div class="judul">Lihat status gunung api</div>
      <div class="sub">Warna kartu menunjukkan level. Ketuk gunung di peta untuk laporan lengkap dari MAGMA Indonesia.</div>
      <div id="st-level" style="display:flex; gap:14px; margin-top:36px;">
        <span style="padding:12px 22px; border-radius:14px; background:#2e7d32; font-size:26px; font-weight:700;">I Normal</span>
        <span style="padding:12px 22px; border-radius:14px; background:#f2c230; color:#2b2400; font-size:26px; font-weight:700;">II Waspada</span>
        <span style="padding:12px 22px; border-radius:14px; background:#ef7d1f; color:#2a1200; font-size:26px; font-weight:700;">III Siaga</span>
        <span style="padding:12px 22px; border-radius:14px; background:#c62828; font-size:26px; font-weight:700;">IV Awas</span>
      </div>
    </div>
{hp("st-hp1", "hp-beranda.png", 1180, 103, 0, 4.6)}
{hp("st-hp2", "hp-tur.png", 1180, 103, 4.2, 3.8)}
{hp("st-hp3", "hp-merapi.png", 1180, 103, 7.6, d - 7.6)}
    <div id="st-c1" class="chip clip" data-start="4.6" data-duration="3.2" style="left:1010px; top:820px;"><b>Tur 1 menit</b> memandu langkah demi langkah</div>
    <div id="st-c2" class="chip clip" data-start="8" data-duration="{d - 8}" style="left:1030px; top:820px;">Rujukan format: <b>MAGMA Indonesia, PVMBG</b></div>
""", "\n".join([
    masuk("#st-teks", 0.2),
    masuk("#st-level span", 1.6, "y: 24, opacity: 0", "y: 0, opacity: 1, stagger: 0.12", 0.5, "back.out(2)"),
    masuk("#st-hp1", 0.5, "y: 120, opacity: 0"),
    masuk("#st-hp2", 4.2, "opacity: 0", "opacity: 1", 0.45, "power2.out"),
    masuk("#st-c1", 4.7, "y: 30, opacity: 0, scale: 0.94", "y: 0, opacity: 1, scale: 1", 0.5, "back.out(1.8)"),
    masuk("#st-hp3", 7.6, "opacity: 0", "opacity: 1", 0.45, "power2.out"),
    masuk("#st-c2", 8.1, "y: 30, opacity: 0, scale: 0.94", "y: 0, opacity: 1, scale: 1", 0.5, "back.out(1.8)"),
    keluar("#root", d - 0.35, 0.3),
]))

# ---------- 3. lokasi dan rute ----------
d = 11
ADEGAN.append(("lokasirute", d))
adegan("lokasirute", d, f"""
    <div class="latar"></div>
    <div id="lr-t1" class="teks clip" data-start="0" data-duration="5.6">
      <span class="nomor">2</span>
      <div class="judul">Cek lokasi rumah</div>
      <div class="sub">Tahu apakah rumah masuk kawasan rawan bencana. Lokasi dibulatkan sekitar 100 meter dan tidak disimpan.</div>
    </div>
    <div id="lr-t2" class="teks clip" data-start="5.4" data-duration="{d - 5.4}">
      <span class="nomor">3</span>
      <div class="judul">Siapkan rute evakuasi</div>
      <div class="sub">Jalan tercepat ke barak terdekat, menghindari zona bahaya dan jalan yang dilaporkan putus.</div>
    </div>
{hp("lr-hp1", "hp-lokasi.png", 1060, 103, 0, d)}
{hp("lr-hp2", "hp-rute.png", 1340, 103, 5.4, d - 5.4)}
""", "\n".join([
    masuk("#lr-t1", 0.2),
    masuk("#lr-hp1", 0.5, "y: 120, opacity: 0"),
    keluar("#lr-t1", 5.0),
    masuk("#lr-t2", 5.5),
    '    tl.to("#lr-hp1", { x: -120, scale: 0.9, opacity: 0.45, duration: 0.7, ease: "power3.inOut" }, 5.4);',
    masuk("#lr-hp2", 5.6, "x: 260, opacity: 0", "x: 0, opacity: 1", 0.8),
    keluar("#root", d - 0.35, 0.3),
]))

# ---------- 4. kabar tanpa internet ----------
d = 13
ADEGAN.append(("kabar", d))
SMS1 = "DAFTAR CANGKRINGAN"
SMS2 = "Terdaftar: kabar gunung api untuk Kec. Cangkringan. Ketik BERHENTI untuk berhenti."
adegan("kabar", d, f"""
    <div class="latar"></div>
    <div id="kb-teks" class="teks clip" data-start="0" data-duration="{d}" style="top:200px; width:700px;">
      <span class="nomor">4</span>
      <div class="judul">Kabar sampai, walau tanpa internet</div>
      <div class="sub">Notifikasi HP, SMS, WhatsApp, videotron desa, dan kentongan suara.</div>
    </div>
{hp("kb-hp", "hp-langganan.png", 960, 103, 0, 6.4)}
    <div id="kb-sms" class="clip" data-start="0" data-duration="6.4" style="position:absolute; left:1420px; top:300px; width:400px;">
      <div style="font-size:22px; color:rgba(255,255,255,0.7); margin-bottom:14px;">SMS ke nomor desa</div>
      <div id="kb-b1" style="margin-left:auto; width:fit-content; padding:16px 22px; border-radius:22px 22px 6px 22px; background:#e64e1e; color:#ffffff; font-size:28px; font-weight:700;">{SMS1}</div>
      <div id="kb-b2" style="margin-top:18px; padding:18px 22px; border-radius:22px 22px 22px 6px; background:#fff; color:#202835; font-size:25px; line-height:1.35;">{SMS2}</div>
    </div>
    <div id="kb-pc" class="pc clip" data-start="6" data-duration="{d - 6}" style="left:880px; top:200px; width:900px; height:600px;">
      <div class="bilah"><i></i><i></i><i></i></div>
      <div class="isi" style="height:560px;"><img src="assets/pc-papan.png" alt=""></div>
    </div>
    <div id="kb-c1" class="chip clip" data-start="6.8" data-duration="{d - 6.8}" style="left:900px; top:840px;"><b>Videotron balai desa</b> berganti tampilan sendiri</div>
""", "\n".join([
    masuk("#kb-teks", 0.2),
    masuk("#kb-hp", 0.5, "y: 120, opacity: 0"),
    masuk("#kb-b1", 1.6, "y: 30, opacity: 0, scale: 0.9", "y: 0, opacity: 1, scale: 1", 0.45, "back.out(1.8)"),
    masuk("#kb-b2", 2.9, "y: 30, opacity: 0, scale: 0.9", "y: 0, opacity: 1, scale: 1", 0.45, "back.out(1.8)"),
    keluar("#kb-hp, #kb-sms", 5.8, 0.4),
    masuk("#kb-pc", 6.1, "y: 80, opacity: 0, scale: 0.96", "y: 0, opacity: 1, scale: 1", 0.8),
    masuk("#kb-c1", 7.0, "y: 30, opacity: 0", "y: 0, opacity: 1", 0.5, "back.out(1.8)"),
    keluar("#root", d - 0.35, 0.3),
]))

# ---------- 5. darurat ----------
d = 10
ADEGAN.append(("darurat", d))
LABEL = 'position:absolute; width:404px; text-align:center; font-size:30px; font-weight:700; top:'
adegan("darurat", d, f"""
    <div class="latar"></div>
    <div id="dr-teks" class="clip" data-start="0" data-duration="{d}" style="position:absolute; left:150px; top:96px; display:flex; align-items:center; gap:28px;">
      <span class="nomor">5</span>
      <div style="font-size:68px; font-weight:800; letter-spacing:-0.02em;">Saat darurat</div>
    </div>
{hp("dr-hp1", "hp-cek.png", 330, 190, 0, d)}
{hp("dr-hp2", "hp-keluarga.png", 758, 190, 0, d)}
{hp("dr-hp3", "hp-dengar.png", 1186, 190, 0, d)}
""".replace('class="hp clip"', 'class="hp kecil clip"') + f"""
    <div id="dr-l1" class="clip" data-start="0" data-duration="{d}" style="{LABEL}952px; left:330px;">Cek keaslian pesan</div>
    <div id="dr-l2" class="clip" data-start="0" data-duration="{d}" style="{LABEL}952px; left:758px;">Cari keluarga</div>
    <div id="dr-l3" class="clip" data-start="0" data-duration="{d}" style="{LABEL}952px; left:1186px;">Dengar kentongan</div>
    <style>.hp.kecil {{ height: 740px; }}</style>
""", "\n".join([
    masuk("#dr-teks", 0.2),
    masuk("#dr-hp1, #dr-l1", 0.6, "y: 140, opacity: 0", "y: 0, opacity: 1", 0.8),
    masuk("#dr-hp2, #dr-l2", 1.6, "y: 140, opacity: 0", "y: 0, opacity: 1", 0.8),
    masuk("#dr-hp3, #dr-l3", 2.6, "y: 140, opacity: 0", "y: 0, opacity: 1", 0.8),
    keluar("#root", d - 0.35, 0.3),
]))

# ---------- 6. petugas ----------
d = 12
ADEGAN.append(("petugas", d))
adegan("petugas", d, f"""
    <div class="latar"></div>
    <div id="pt-teks" class="clip" data-start="0" data-duration="{d}" style="position:absolute; left:150px; top:90px; width:1620px;">
      <div style="font-size:30px; font-weight:700; color:#e64e1e; letter-spacing:0.06em;">UNTUK PETUGAS BPBD, DESA, DAN POSKO</div>
      <div style="margin-top:10px; font-size:64px; font-weight:800; letter-spacing:-0.02em;">Pilih peran, ikuti alur kerja bernomor</div>
    </div>
    <div id="pt-pc" class="pc clip" data-start="0" data-duration="{d}" style="left:240px; top:280px; width:1440px; height:740px;">
      <div class="bilah"><i></i><i></i><i></i></div>
      <div class="isi" style="height:700px;">
        <img id="pt-masuk" class="clip" data-start="0" data-duration="4.4" src="assets/pc-masuk.png" alt="">
        <img id="pt-ops" class="clip" data-start="4" data-duration="{d - 4}" src="assets/pc-ops.png" alt="" style="transform-origin: 0 0;">
      </div>
    </div>
    <div id="pt-c1" class="chip clip" data-start="1.6" data-duration="2.6" style="left:1060px; top:860px;"><b>Akun contoh</b>: ketuk satu peran untuk mencoba</div>
    <div id="pt-c2" class="chip clip" data-start="7.6" data-duration="{d - 7.6}" style="left:1060px; top:900px;"><b>Persiapan → saat status naik → pengungsian → pemulihan</b></div>
""", "\n".join([
    masuk("#pt-teks", 0.2),
    masuk("#pt-pc", 0.4, "y: 100, opacity: 0"),
    masuk("#pt-c1", 1.8, "y: 30, opacity: 0", "y: 0, opacity: 1", 0.5, "back.out(1.8)"),
    masuk("#pt-ops", 4.0, "opacity: 0", "opacity: 1", 0.5, "power2.out"),
    '    tl.fromTo("#pt-ops", { scale: 1, x: 0, y: 0 }, { scale: 1.55, x: -300, y: -230, duration: 1.6, ease: "power3.inOut" }, 6.0);',
    masuk("#pt-c2", 7.8, "y: 30, opacity: 0", "y: 0, opacity: 1", 0.5, "back.out(1.8)"),
    keluar("#root", d - 0.35, 0.3),
]))

# ---------- 7. penutup ----------
d = 7
ADEGAN.append(("penutup", d))
adegan("penutup", d, f"""
    <div id="pn-foto" class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:-40px; background:url(assets/desa-abu-merapi.jpg) center/cover;"></div>
    <div class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:0; background:linear-gradient(0deg, rgba(32,40,53,0.95) 15%, rgba(32,40,53,0.6) 100%);"></div>
    <div id="pn-t1" class="clip" data-start="0" data-duration="{d}" style="position:absolute; left:150px; top:250px; width:1500px;">
      <div style="display:flex; align-items:center; gap:22px; margin-bottom:40px;">
        <img src="assets/mark-terang.png" alt="" style="width:92px; height:92px; object-fit:contain;">
        <div style="font-size:48px; font-weight:800; letter-spacing:-0.02em;">Gethok Tular</div>
      </div>
      <div style="font-size:84px; font-weight:800; letter-spacing:-0.02em;">Mulai dari tombol <span style="color:#e64e1e;">Panduan</span></div>
      <div style="margin-top:18px; font-size:44px; color:rgba(255,255,255,0.88);">di beranda Gethok Tular. Gratis, tanpa akun.</div>
    </div>
    <div id="pn-sumber" class="clip" data-start="0" data-duration="{d}" style="position:absolute; left:150px; top:760px; width:1600px; font-size:30px; line-height:1.45; color:rgba(255,255,255,0.85);">
      Sumber data: MAGMA Indonesia, PVMBG.<br>Gethok Tular bukan kanal peringatan resmi PVMBG.
    </div>
    <div class="kredit clip" data-start="0" data-duration="{d}">Foto: AusAID/Jeong Park, CC BY 2.0</div>
""", "\n".join([
    '    tl.fromTo("#pn-foto", { scale: 1.08 }, { scale: 1.0, duration: 7, ease: "none" }, 0);',
    masuk("#pn-t1", 0.4),
    masuk("#pn-sumber", 1.6, "y: 30, opacity: 0", "y: 0, opacity: 1", 0.6),
]))

# ---------- index ----------
mulai = 0.0
host = []
for cid, dur in ADEGAN:
    host.append(f'''      <div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{mulai}" data-duration="{dur}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>''')
    mulai += dur
total = mulai
(P / "index.html").write_text(f"""<!doctype html>
<html lang="id">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #202835; }}
      #root {{ width: 100%; height: 100%; font-family: 'Outfit', sans-serif; }}
      .label-demo {{ position: absolute; z-index: 100; top: 36px; right: 52px; padding: 12px 20px; border-radius: 16px; background: #202835; border: 2px solid #e64e1e; color: #ffffff; font: 700 25px 'Outfit', sans-serif; letter-spacing: 0.04em; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
{chr(10).join(host)}
      <div class="label-demo">DEMO · DATA CONTOH</div>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""", encoding="utf-8")
print("total", total, [c for c, _ in ADEGAN])
