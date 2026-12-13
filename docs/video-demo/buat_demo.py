"""Video demonstrasi Gethok Tular sekitar 5 menit: 16 adegan, tanpa narasi, teks di layar.

Menulis demo5/compositions/*.html, demo5/index.html, dan demo5/adegan.json (waktu adegan untuk audio).
"""
import json
from pathlib import Path

P = Path(r"D:/Lomba/MAGMA-API-Hackathon-2026/video-tutorial/demo5")
(P / "compositions").mkdir(parents=True, exist_ok=True)

NAVY, NAVY7, BARA = "#202835", "#343e4d", "#e64e1e"

GAYA = f"""
  #root {{ position: absolute; inset: 0; overflow: hidden; background: {NAVY}; font-family: 'Outfit', sans-serif; color: #fff; }}
  .latar {{ position: absolute; inset: 0; background: radial-gradient(1300px 900px at 75% 45%, {NAVY7} 0%, {NAVY} 64%); }}
  .bab {{ position: absolute; left: 150px; top: 64px; font-size: 24px; font-weight: 700; letter-spacing: 0.14em; color: {BARA}; }}
  .teks {{ position: absolute; left: 150px; top: 230px; width: 820px; }}
  .judul {{ font-size: 70px; line-height: 1.05; font-weight: 800; letter-spacing: -0.02em; }}
  .sub {{ margin-top: 24px; font-size: 32px; line-height: 1.38; color: rgba(255,255,255,0.84); }}
  .poin {{ margin-top: 30px; display: flex; flex-direction: column; gap: 16px; }}
  .poin div {{ font-size: 28px; line-height: 1.3; padding-left: 34px; position: relative; color: rgba(255,255,255,0.92); }}
  .poin div::before {{ content: ''; position: absolute; left: 0; top: 11px; width: 14px; height: 14px; border-radius: 4px; background: {BARA}; }}
  .hp {{ position: absolute; width: 390px; height: 844px; border-radius: 56px; background: #05090c; padding: 13px; box-shadow: 0 40px 90px rgba(0,0,0,0.55), inset 0 0 0 2px #3a4556; }}
  .hp .layar {{ position: relative; width: 100%; height: 100%; border-radius: 44px; overflow: hidden; background: #f7f6f2; }}
  .hp img {{ position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; object-position: top; }}
  .pc {{ position: absolute; border-radius: 16px; overflow: hidden; background: #f7f6f2; box-shadow: 0 40px 90px rgba(0,0,0,0.55); }}
  .pc .bilah {{ height: 36px; background: #161c26; display: flex; align-items: center; gap: 9px; padding-left: 16px; }}
  .pc .bilah i {{ width: 12px; height: 12px; border-radius: 50%; background: #4a5568; display: block; }}
  .pc .isi {{ position: relative; overflow: hidden; }}
  .pc .isi img {{ position: absolute; left: 0; top: 0; width: 100%; }}
  .chip {{ position: absolute; padding: 15px 22px; border-radius: 16px; background: #fff; color: {NAVY}; font-size: 26px; font-weight: 700; box-shadow: 0 18px 40px rgba(0,0,0,0.35); }}
  .chip b {{ color: {BARA}; }}
  .kotak {{ position: absolute; border-radius: 22px; background: rgba(255,255,255,0.06); border: 2px solid rgba(255,255,255,0.16); padding: 22px 26px; }}
  .kotak h4 {{ font-size: 28px; font-weight: 800; margin-bottom: 8px; }}
  .kotak p {{ font-size: 21px; line-height: 1.35; color: rgba(255,255,255,0.78); }}
  .kode {{ font-family: 'JetBrains Mono', 'Consolas', monospace; }}
  .sumber {{ position: absolute; left: 150px; bottom: 56px; font-size: 19px; color: rgba(255,255,255,0.6); }}
  .label-est {{ display: inline-block; padding: 6px 14px; border-radius: 10px; background: #fff2d4; color: #8a5a00; font-size: 22px; font-weight: 800; letter-spacing: 0.06em; }}
"""

ADEGAN: list[tuple[str, float]] = []


def adegan(cid: str, durasi: float, isi: str, skrip: list[str]) -> None:
    ADEGAN.append((cid, durasi))
    html = f"""<template>
  <style>{GAYA}</style>
  <div id="root" data-composition-id="{cid}" data-width="1920" data-height="1080">
{isi}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join(skrip)}
    window.__timelines["{cid}"] = tl;
  </script>
</template>
"""
    (P / "compositions" / f"{cid}.html").write_text(html, encoding="utf-8")


def clip(id_, start, dur, cls="", style="", inner=""):
    c = f' class="{cls} clip"' if cls else ' class="clip"'
    return f'    <div id="{id_}"{c} data-start="{start}" data-duration="{dur}" style="{style}">{inner}</div>'


def hp(id_, src, left, top, start, dur, skala=1.0):
    s = f" width:{round(390 * skala)}px; height:{round(844 * skala)}px; border-radius:{round(56 * skala)}px;" if skala != 1 else ""
    return (f'    <div id="{id_}" class="hp clip" data-start="{start}" data-duration="{dur}" '
            f'style="left:{left}px; top:{top}px;{s}"><div class="layar">'
            f'<img id="{id_}-img" src="assets/{src}" alt=""></div></div>')


def pc(id_, src, left, top, w, h, start, dur):
    return (f'    <div id="{id_}" class="pc clip" data-start="{start}" data-duration="{dur}" '
            f'style="left:{left}px; top:{top}px; width:{w}px; height:{h}px;">'
            f'<div class="bilah"><i></i><i></i><i></i></div>'
            f'<div class="isi" style="height:{h - 36}px;"><img id="{id_}-img" src="assets/{src}" alt=""></div></div>')


def masuk(sel, t, dari="y: 60, opacity: 0", ke="y: 0, opacity: 1", d=0.7, ease="power3.out"):
    return f'    tl.fromTo("{sel}", {{ {dari} }}, {{ {ke}, duration: {d}, ease: "{ease}" }}, {t});'


def pop(sel, t, d=0.5):
    return masuk(sel, t, "y: 26, opacity: 0, scale: 0.92", "y: 0, opacity: 1, scale: 1", d, "back.out(1.8)")


def keluar(sel, t, d=0.4):
    return f'    tl.to("{sel}", {{ opacity: 0, duration: {d}, ease: "power2.in" }}, {t});'


def tutup(d):
    return keluar("#root", d - 0.4, 0.35)


def bab(id_, d, teks):
    return clip(id_, 0, d, "bab", "", teks)


# ================= 1. pembuka =================
d = 16
adegan("pembuka", d, f"""
    <div id="pb-lukisan" class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:-50px; background:url(assets/merapi-raden-saleh-1865.jpg) center/cover;"></div>
    <div class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:0; background:linear-gradient(90deg, rgba(32,40,53,0.94) 0%, rgba(32,40,53,0.62) 55%, rgba(32,40,53,0.3) 100%);"></div>
{clip("pb-a", 0, 5.2, "", "position:absolute; left:150px; top:330px; width:1300px;", '<div style="font-size:150px; font-weight:800; letter-spacing:-0.03em; line-height:1;">127</div><div style="font-size:52px; font-weight:700; margin-top:10px;">gunung api aktif di Indonesia</div>')}
{clip("pb-b", 5, 5.2, "", "position:absolute; left:150px; top:330px; width:1400px;", '<div style="font-size:150px; font-weight:800; letter-spacing:-0.03em; line-height:1;">5 juta+</div><div style="font-size:52px; font-weight:700; margin-top:10px;">warga tinggal di kawasan rawan bencana gunung api</div>')}
{clip("pb-c", 10, 6, "", "position:absolute; left:150px; top:300px; width:1500px;", f'<div style="font-size:84px; font-weight:800; letter-spacing:-0.02em; line-height:1.05;">Saat status naik, kabar resmi<br>harus sampai ke <span style="color:{BARA};">rumah terakhir</span>.</div>')}
{clip("pb-src", 0, d, "sumber", "", "Sumber angka: Kementerian ESDM/Badan Geologi (2018); CNN Indonesia mengutip PVMBG (2025). Lukisan: Raden Saleh, Merapi (1865), domain publik.")}
""", [
    '    tl.fromTo("#pb-lukisan", { scale: 1.0 }, { scale: 1.1, duration: 16, ease: "none" }, 0);',
    masuk("#pb-a", 0.5, "y: 50, opacity: 0, filter: 'blur(8px)'", "y: 0, opacity: 1, filter: 'blur(0px)'", 0.9),
    keluar("#pb-a", 4.7),
    masuk("#pb-b", 5.3, "y: 50, opacity: 0, filter: 'blur(8px)'", "y: 0, opacity: 1, filter: 'blur(0px)'", 0.9),
    keluar("#pb-b", 9.6),
    masuk("#pb-c", 10.3, "y: 50, opacity: 0", "y: 0, opacity: 1", 0.9),
    tutup(d),
])

# ================= 2. celah =================
d = 17
RANTAI = [("Laporan PVMBG terbit", "MAGMA Indonesia"), ("Diteruskan berantai", "grup WhatsApp, telepon"),
          ("Sinyal hilang", "2.121 desa tanpa 4G"), ("Warga di lereng", "belum tentu tahu")]
kartu = "".join(
    f'<div class="rk" style="position:absolute; left:{150 + i * 420}px; top:430px; width:370px; height:170px; border-radius:22px; '
    f'background:{"rgba(230,78,30,0.16)" if i >= 2 else "rgba(255,255,255,0.07)"}; border:2px solid {"#e64e1e" if i >= 2 else "rgba(255,255,255,0.2)"}; padding:26px;">'
    f'<div style="font-size:32px; font-weight:800;">{a}</div><div style="font-size:24px; margin-top:10px; color:rgba(255,255,255,0.75);">{b}</div></div>'
    for i, (a, b) in enumerate(RANTAI))
panah = "".join(f'<div class="pn" style="position:absolute; left:{525 + i * 420}px; top:498px; font-size:44px; color:rgba(255,255,255,0.5);">→</div>' for i in range(3))
adegan("celah", d, f"""
    <div class="latar"></div>
{bab("cl-bab", d, "MASALAH")}
{clip("cl-t", 0, 9.6, "", "position:absolute; left:150px; top:170px; width:1600px;", '<div class="judul">Kabar resmi sudah terbit, tetapi rantainya putus di desa.</div>')}
{clip("cl-rantai", 0, 9.6, "", "position:absolute; inset:0;", kartu + panah)}
{clip("cl-src", 0, 9.6, "sumber", "", "Semeru, 4 Desember 2021: 51 korban jiwa (BNPB). Desa tanpa 4G: BAKTI Komdigi via detikFinance (2025).")}
{clip("cl-merek", 9.6, d - 9.6, "", "position:absolute; left:150px; top:330px; width:1600px;", f'<div style="display:flex; align-items:center; gap:40px;"><img src="assets/mark-terang.png" alt="" style="width:170px; height:170px; object-fit:contain;"><div style="font-size:130px; font-weight:800; letter-spacing:-0.03em;">Gethok Tular</div></div><div style="margin-top:26px; font-size:44px; line-height:1.3; color:rgba(255,255,255,0.9);">Meneruskan kabar resmi MAGMA Indonesia sampai rumah terakhir, <span style="color:{BARA}; font-weight:700;">dengan atau tanpa internet</span>.</div>')}
""", [
    masuk("#cl-t", 0.3),
    masuk(".rk", 1.2, "x: -40, opacity: 0", "x: 0, opacity: 1, stagger: 0.9", 0.6),
    masuk(".pn", 1.7, "opacity: 0", "opacity: 1, stagger: 0.9", 0.4, "power2.out"),
    '    tl.to(".rk:nth-child(3), .rk:nth-child(4)", { x: "+=6", duration: 0.07, repeat: 9, yoyo: true, ease: "none" }, 5.6);',
    keluar("#cl-t, #cl-rantai, #cl-src", 9.0, 0.5),
    masuk("#cl-merek", 9.9, "y: 40, opacity: 0, filter: 'blur(10px)'", "y: 0, opacity: 1, filter: 'blur(0px)'", 1.0),
    tutup(d),
])

# ================= 3. arsitektur =================
d = 27
KANAL = [("HP warga", "web & PWA, notifikasi ntfy"), ("SMS", "HP gerbang desa + SIM biasa"), ("WhatsApp", "opsional, Business API"),
         ("Videotron desa", "papan layar penuh"), ("Kentongan LoRa", "node ESP32, mesh 920 MHz"), ("Pengeras suara masjid", "audio naskah + nada data")]
kn = "".join(
    f'<div class="kn" style="position:absolute; left:1390px; top:{150 + i * 128}px; width:400px; height:108px; border-radius:18px; background:rgba(255,255,255,0.07); border:2px solid rgba(255,255,255,0.18); padding:16px 22px;">'
    f'<div style="font-size:28px; font-weight:800;">{a}</div><div style="font-size:20px; color:rgba(255,255,255,0.72); margin-top:4px;">{b}</div></div>'
    for i, (a, b) in enumerate(KANAL))
garis = "".join(
    f'<path class="gr" d="M 1210 540 C 1300 540, 1300 {204 + i * 128}, 1390 {204 + i * 128}" fill="none" stroke="#e64e1e" stroke-width="4" stroke-dasharray="320" stroke-dashoffset="320"/>'
    for i in range(6))
denyut = "".join(f'<circle class="dn dn{i}" r="9" fill="#ffffff" cx="1210" cy="540" opacity="0"/>' for i in range(6))
adegan("arsitektur", d, f"""
    <div class="latar"></div>
{bab("ar-bab", d, "CARA KERJA")}
{clip("ar-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1100px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Satu pintu ke MAGMA, enam jalan ke warga</div>')}
    <div class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:0;"><svg width="1920" height="1080" style="position:absolute; inset:0;">
      <path id="ar-g1" d="M 530 540 L 760 540" fill="none" stroke="#e64e1e" stroke-width="4" stroke-dasharray="230" stroke-dashoffset="230"/>
      {garis}{denyut}
      <circle id="ar-d0" r="10" fill="#ffffff" cx="530" cy="540" opacity="0"/>
    </svg></div>
{clip("ar-magma", 0, d, "kotak", "left:150px; top:330px; width:380px; height:420px;", '<h4>API MAGMA Indonesia</h4><p>PVMBG · Badan Geologi</p><div class="kode" style="margin-top:22px; font-size:19px; line-height:1.75; color:rgba(255,255,255,0.85);">VAR · VEN · VONA<br>status gunung api<br>gempa & tsunami<br>gerakan tanah<br>peta WMS · CAP</div>')}
{clip("ar-server", 0, d, "kotak", f"left:760px; top:300px; width:450px; height:480px; background:rgba(230,78,30,0.12); border-color:{BARA};", '<div style="display:flex; align-items:center; gap:14px;"><img src="assets/mark-terang.png" alt="" style="width:54px; height:54px; object-fit:contain;"><h4 style="margin:0;">Server Gethok Tular</h4></div><div class="poin" style="margin-top:18px; gap:12px;"><div style="font-size:21px;">Login 1x/jam, token terenkripsi</div><div style="font-size:21px;">Kuota 50/menit, cache, polling 2–30 menit</div><div style="font-size:21px;">Teks resmi tidak diubah</div><div style="font-size:21px;">Tanda tangan Ed25519 + log transparansi</div><div style="font-size:21px;">Cocokkan kecamatan & zona bahaya</div></div>')}
{clip("ar-kanal", 0, d, "", "position:absolute; inset:0;", kn)}
{clip("ar-c", 17, d - 17, "chip", "left:150px; top:860px;", "Hanya server yang memanggil MAGMA. <b>Kunci rahasia tidak pernah sampai ke HP.</b>")}
""", [
    masuk("#ar-t", 0.2),
    masuk("#ar-magma", 0.8, "x: -60, opacity: 0", "x: 0, opacity: 1", 0.8),
    '    tl.to("#ar-g1", { strokeDashoffset: 0, duration: 1.0, ease: "power2.inOut" }, 2.2);',
    masuk("#ar-server", 3.0, "scale: 0.9, opacity: 0", "scale: 1, opacity: 1", 0.8, "back.out(1.6)"),
    masuk(".poin div", 4.0, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 0.55", 0.45),
    '    tl.to(".gr", { strokeDashoffset: 0, duration: 0.8, stagger: 0.35, ease: "power2.inOut" }, 7.6);',
    masuk(".kn", 7.9, "x: 40, opacity: 0", "x: 0, opacity: 1, stagger: 0.35", 0.55),
    # denyut data mengalir: MAGMA -> server, lalu server -> tiap kanal
    *[f'    tl.fromTo("#ar-d0", {{ attr: {{ cx: 530 }}, opacity: 1 }}, {{ attr: {{ cx: 760 }}, opacity: 1, duration: 0.7, ease: "power1.inOut" }}, {t}); tl.set("#ar-d0", {{ opacity: 0 }}, {t + 0.72});' for t in (11.0, 14.0, 20.0, 23.0)],
    *[f'    tl.fromTo(".dn{i}", {{ attr: {{ cx: 1210, cy: 540 }}, opacity: 1 }}, {{ attr: {{ cx: 1390, cy: {204 + i * 128} }}, opacity: 1, duration: 0.6, ease: "power1.in" }}, {t + 0.8 + i * 0.12}); tl.set(".dn{i}", {{ opacity: 0 }}, {t + 1.42 + i * 0.12});' for t in (11.0, 14.0, 20.0, 23.0) for i in range(6)],
    pop("#ar-c", 17.2),
    tutup(d),
])

# ================= 4. warga: status gunung =================
d = 21
adegan("status", d, f"""
    <div class="latar"></div>
{bab("st-bab", d, "WARGA · WEB PONSEL")}
{clip("st-t", 0, d, "teks", "", '<div class="judul">Status 69 gunung api, langsung dari MAGMA</div><div class="sub">Tanpa akun dan tanpa unduh aplikasi. Peta satu layar, warna level, dan foto tiap gunung.</div>' + '<div id="st-lv" style="display:flex; gap:12px; margin-top:34px;"><span style="padding:11px 20px; border-radius:13px; background:#2e7d32; font-size:25px; font-weight:700;">I Normal</span><span style="padding:11px 20px; border-radius:13px; background:#f2c230; color:#2b2400; font-size:25px; font-weight:700;">II Waspada</span><span style="padding:11px 20px; border-radius:13px; background:#ef7d1f; color:#2a1200; font-size:25px; font-weight:700;">III Siaga</span><span style="padding:11px 20px; border-radius:13px; background:#c62828; font-size:25px; font-weight:700;">IV Awas</span></div>' + '<div class="poin"><div>Teks rekomendasi tampil persis seperti laporan resmi</div><div>Tanggal ditulis “laporan terakhir”, bukan ditafsir ulang</div><div>Data lama diberi tanda, tidak tampil sebagai terkini</div></div>')}
{hp("st-h1", "hp-beranda.png", 1110, 118, 0, 7.4)}
{hp("st-h2", "hp-tur.png", 1110, 118, 7, 6.6)}
{hp("st-h3", "hp-merapi.png", 1110, 118, 13.2, d - 13.2)}
{clip("st-c1", 7.4, 6, "chip", "left:1010px; top:900px;", "<b>Tur 1 menit</b> pada kunjungan pertama")}
{clip("st-c2", 13.6, d - 13.6, "chip", "left:990px; top:900px;", "Sumber: <b>MAGMA Indonesia, PVMBG</b> + waktu")}
""", [
    masuk("#st-t", 0.3),
    masuk("#st-lv span", 1.4, "y: 20, opacity: 0", "y: 0, opacity: 1, stagger: 0.12", 0.45, "back.out(2)"),
    masuk("#st-t .poin div", 3.0, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 1.2", 0.5),
    masuk("#st-h1", 0.6, "y: 140, opacity: 0"),
    '    tl.fromTo("#st-h1-img", { objectPosition: "50% 0%" }, { objectPosition: "50% 0%", duration: 1 }, 0);',
    masuk("#st-h2", 7.0, "opacity: 0", "opacity: 1", 0.45, "power2.out"),
    pop("#st-c1", 7.6),
    masuk("#st-h3", 13.2, "opacity: 0", "opacity: 1", 0.45, "power2.out"),
    pop("#st-c2", 13.8),
    tutup(d),
])

# ================= 5. warga: kabar dan langganan =================
d = 18
adegan("kabar", d, f"""
    <div class="latar"></div>
{bab("kb-bab", d, "WARGA · WEB PONSEL")}
{clip("kb-t", 0, d, "teks", "", '<div class="judul">Kabar dan langganan per kecamatan</div><div class="sub">Laporan aktivitas, erupsi, abu vulkanik, gempa, dan gerakan tanah dalam satu daftar.</div><div class="poin"><div>Pilih provinsi, kabupaten, kecamatan, lalu langganan</div><div>Notifikasi lewat ntfy, aplikasi sumber terbuka</div><div>Setiap kabar punya kode cek keaslian</div></div>')}
{hp("kb-h1", "hp-kabar.png", 1020, 118, 0, d)}
{hp("kb-h2", "hp-langganan.png", 1440, 118, 5.5, d - 5.5)}
""", [
    masuk("#kb-t", 0.3),
    masuk("#kb-t .poin div", 2.2, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 1.4", 0.5),
    masuk("#kb-h1", 0.6, "y: 140, opacity: 0"),
    masuk("#kb-h2", 5.5, "x: 200, opacity: 0", "x: 0, opacity: 1", 0.8),
    tutup(d),
])

# ================= 6. warga: lokasi dan rute =================
d = 18
adegan("lokasirute", d, f"""
    <div class="latar"></div>
{bab("lr-bab", d, "WARGA · WEB PONSEL")}
{clip("lr-t1", 0, 8.6, "teks", "", '<div class="judul">Apakah rumah saya di zona bahaya?</div><div class="sub">Titik dari GPS atau peta dicek ke layanan lokasi MAGMA. Koordinat dibulatkan sekitar 100 meter dan tidak disimpan.</div>')}
{clip("lr-t2", 8.4, d - 8.4, "teks", "", '<div class="judul">Rute ke pengungsian</div><div class="sub">Rute tercepat dihitung Valhalla di server sendiri, menghindari zona aktif dan jalan putus yang sudah diverifikasi BPBD.</div><div class="poin"><div>Jalan kaki, motor, atau mobil</div><div>Okupansi pengungsian tujuan terlihat</div></div>')}
{hp("lr-h1", "hp-lokasi.png", 1060, 118, 0, d)}
{hp("lr-h2", "hp-rute.png", 1400, 118, 8.4, d - 8.4)}
""", [
    masuk("#lr-t1", 0.3),
    masuk("#lr-h1", 0.6, "y: 140, opacity: 0"),
    keluar("#lr-t1", 8.0),
    masuk("#lr-t2", 8.6),
    '    tl.to("#lr-h1", { x: -110, scale: 0.9, opacity: 0.45, duration: 0.7, ease: "power3.inOut" }, 8.4);',
    masuk("#lr-h2", 8.6, "x: 240, opacity: 0", "x: 0, opacity: 1", 0.8),
    masuk("#lr-t2 .poin div", 10.4, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 1.2", 0.5),
    tutup(d),
])

# ================= 7. SMS dan WhatsApp =================
d = 23
B = "padding:16px 22px; font-size:25px; line-height:1.35; max-width:520px;"
adegan("smswa", d, f"""
    <div class="latar"></div>
{bab("sw-bab", d, "KANAL · SMS & WHATSAPP")}
{clip("sw-t", 0, d, "teks", "width:700px;", '<div class="judul">HP biasa pun bisa menerima</div><div class="sub">Warga cukup mengirim SMS ke nomor desa. Satu ponsel Android dengan kartu SIM biasa di kantor desa menjadi gerbang SMS.</div><div class="poin"><div>Perintah DAFTAR, BERHENTI, CEK, INFO</div><div>Perangkat desa bisa mendaftarkan lansia</div><div>Nomor disimpan terenkripsi</div><div>WhatsApp Business opsional</div></div>')}
    <div class="clip" data-start="0" data-duration="11.6" style="position:absolute; left:1000px; top:150px; width:760px; height:800px; border-radius:30px; background:#111722; padding:34px;">
      <div style="font-size:22px; color:rgba(255,255,255,0.6); margin-bottom:22px;">SMS · Nomor gerbang desa Cangkringan</div>
      <div id="sw-b1" style="margin-left:auto; width:fit-content; {B} border-radius:22px 22px 6px 22px; background:{BARA}; font-weight:700;">DAFTAR CANGKRINGAN</div>
      <div id="sw-b2" style="margin-top:18px; width:fit-content; {B} border-radius:22px 22px 22px 6px; background:#fff; color:{NAVY};">Terdaftar: kabar gunung api untuk Kec. Cangkringan. Ketik BERHENTI untuk berhenti.</div>
      <div id="sw-b3" style="margin-top:26px; width:fit-content; {B} border-radius:22px 22px 22px 6px; background:#fff; color:{NAVY};"><b>[Gunung Merapi] Laporan Aktivitas 13/12 06:00 WIB</b><br>Masyarakat tidak melakukan kegiatan apa pun di daerah potensi bahaya. Kode cek: <b>A1F3</b><br><span style="font-size:20px; color:#5a6474;">Sumber MAGMA-PVMBG, bukan kanal resmi</span></div>
      <div id="sw-b4" style="margin-top:18px; margin-left:auto; width:fit-content; {B} border-radius:22px 22px 6px 22px; background:{BARA}; font-weight:700;">CEK A1F3</div>
    </div>
{pc("sw-pc", "pc-kanal.png", 940, 170, 860, 560, 11.4, d - 11.4)}
{clip("sw-c", 12.2, d - 12.2, "chip", "left:940px; top:780px;", "Petugas melihat <b>pelanggan per wilayah</b> dan riwayat kirim")}
""", [
    masuk("#sw-t", 0.3),
    masuk("#sw-t .poin div", 3.0, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 1.6", 0.5),
    pop("#sw-b1", 1.4), pop("#sw-b2", 3.0), pop("#sw-b3", 5.2), pop("#sw-b4", 8.4),
    keluar("#sw-b1, #sw-b2, #sw-b3, #sw-b4", 11.0, 0.4),
    masuk("#sw-pc", 11.5, "y: 80, opacity: 0, scale: 0.96", "y: 0, opacity: 1, scale: 1", 0.8),
    '    tl.to("#sw-pc-img", { y: -160, duration: 8, ease: "sine.inOut" }, 13.5);',
    pop("#sw-c", 12.4),
    tutup(d),
])

# ================= 8. kentongan IoT =================
d = 27
SIMPUL = [("BPBD · dasbor", 150, 330), ("Broker MQTT", 520, 330), ("Gerbang kecamatan", 890, 330)]
DESA = [("Glagaharjo", 1330, 200), ("Kepuharjo", 1530, 400), ("Umbulharjo", 1330, 600)]
sim = "".join(f'<div class="sm" style="position:absolute; left:{x}px; top:{y}px; width:300px; height:120px; border-radius:20px; background:rgba(255,255,255,0.07); border:2px solid rgba(255,255,255,0.2); padding:18px 22px;"><div style="font-size:27px; font-weight:800;">{a}</div><div style="font-size:19px; color:rgba(255,255,255,0.72); margin-top:4px;">{["tombol Umumkan + konfirmasi", "TLS port 8883, ACL per akun", "Meshtastic, pita 920–923 MHz"][i]}</div></div>' for i, (a, x, y) in enumerate(SIMPUL))
desa = "".join(f'<div class="ds" style="position:absolute; left:{x}px; top:{y}px; width:250px; height:110px; border-radius:20px; background:rgba(230,78,30,0.14); border:2px solid {BARA}; padding:16px 20px;"><div style="font-size:26px; font-weight:800;">Node {a}</div><div style="font-size:18px; color:rgba(255,255,255,0.75); margin-top:4px;">ESP32 LoRa · OLED · relai</div></div>' for a, x, y in DESA)
adegan("kentongan", d, f"""
    <div class="latar"></div>
{bab("kt-bab", d, "IOT · KENTONGAN LORA MESH")}
{clip("kt-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1100px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Kentongan digital yang tetap jalan saat sinyal HP padam</div>')}
    <div class="clip" data-start="0" data-duration="14" style="position:absolute; inset:0;"><svg width="1920" height="1080" style="position:absolute; inset:0;">
      <path class="kg" d="M 450 390 L 520 390" stroke="#e64e1e" stroke-width="4" fill="none" stroke-dasharray="70" stroke-dashoffset="70"/>
      <path class="kg" d="M 820 390 L 890 390" stroke="#e64e1e" stroke-width="4" fill="none" stroke-dasharray="70" stroke-dashoffset="70"/>
      <path class="kg" d="M 1190 390 C 1260 390, 1260 255, 1330 255" stroke="#e64e1e" stroke-width="4" fill="none" stroke-dasharray="260" stroke-dashoffset="260"/>
      <path class="kg" d="M 1190 390 C 1360 390, 1400 455, 1530 455" stroke="#e64e1e" stroke-width="4" fill="none" stroke-dasharray="380" stroke-dashoffset="380"/>
      <path class="kg" d="M 1190 390 C 1260 390, 1260 655, 1330 655" stroke="#e64e1e" stroke-width="4" fill="none" stroke-dasharray="380" stroke-dashoffset="380"/>
      <circle class="gel" cx="1455" cy="255" r="40" fill="none" stroke="#e64e1e" stroke-width="3" opacity="0"/>
      <circle class="gel" cx="1655" cy="455" r="40" fill="none" stroke="#e64e1e" stroke-width="3" opacity="0"/>
      <circle class="gel" cx="1455" cy="655" r="40" fill="none" stroke="#e64e1e" stroke-width="3" opacity="0"/>
    </svg></div>
{clip("kt-simpul", 0, 14, "", "position:absolute; inset:0;", sim + desa)}
{clip("kt-pesan", 0, 14, "", "position:absolute; left:150px; top:790px; width:1620px;", '<div style="font-size:22px; color:rgba(255,255,255,0.6); margin-bottom:10px;">Pesan maksimal 200 byte yang tampil di layar OLED node</div><div id="kt-kode" class="kode" style="font-size:30px; padding:20px 26px; border-radius:16px; background:#0d121a; color:#ffd9c9; white-space:nowrap; overflow:hidden; width:0;">GT|A1F3|MERAPI L3|Radius 3km dr puncak|13/12 06:00|MAGMA-PVMBG bukan kanal resmi</div>')}
{pc("kt-pc", "pc-kentongan.png", 860, 200, 940, 620, 13.6, d - 13.6)}
{clip("kt-t2", 13.6, d - 13.6, "teks", "top:340px; width:640px;", '<div class="poin" style="margin-top:0;"><div>Tidak ada pesan ke node tanpa konfirmasi petugas</div><div>Node membalas ACK dan status baterai</div><div>Perangkat desa menekan UMUMKAN untuk menyalakan pengeras suara</div><div>Laporan balik: 1 evakuasi selesai, 2 butuh jemput, 3 jalan putus</div></div>')}
""", [
    masuk("#kt-t", 0.2),
    masuk(".sm", 0.8, "y: 30, opacity: 0", "y: 0, opacity: 1, stagger: 0.6", 0.5),
    '    tl.to(".kg", { strokeDashoffset: 0, duration: 0.6, stagger: 0.45, ease: "power2.inOut" }, 2.4);',
    masuk(".ds", 4.4, "scale: 0.85, opacity: 0", "scale: 1, opacity: 1, stagger: 0.3", 0.5, "back.out(1.8)"),
    '    tl.fromTo(".gel", { attr: { r: 30 }, opacity: 0.9 }, { attr: { r: 150 }, opacity: 0, duration: 1.4, stagger: 0.25, ease: "power2.out" }, 6.0);',
    '    tl.fromTo(".gel", { attr: { r: 30 }, opacity: 0.9 }, { attr: { r: 150 }, opacity: 0, duration: 1.4, stagger: 0.25, ease: "power2.out" }, 9.0);',
    masuk("#kt-pesan", 6.4, "y: 30, opacity: 0", "y: 0, opacity: 1", 0.5),
    '    tl.to("#kt-kode", { width: 1620, duration: 3.2, ease: "steps(70)" }, 7.0);',
    keluar("#kt-simpul, #kt-pesan", 13.0, 0.5),
    masuk("#kt-pc", 13.8, "x: 120, opacity: 0", "x: 0, opacity: 1", 0.8),
    masuk("#kt-t2 .poin div", 14.6, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 2.2", 0.5),
    tutup(d),
])

# ================= 9. pengeras suara masjid =================
d = 22
batang = "".join(f'<div class="bt" style="width:14px; height:{40 + (i * 37) % 120}px; border-radius:7px; background:{BARA};"></div>' for i in range(34))
adegan("masjid", d, f"""
    <div class="latar"></div>
{bab("mj-bab", d, "KANAL · PENGERAS SUARA MASJID & BALAI DESA")}
{clip("mj-t", 0, d, "teks", "top:200px; width:860px;", '<div class="judul">Diumumkan lewat toa, ditangkap HP warga</div><div class="sub">Naskah pengumuman disusun dari kabar resmi dan dibacakan apa adanya oleh suara Indonesia eSpeak NG. Setelah itu, nada data “tiit-tiit” membawa kabar yang sama.</div>')}
{clip("mj-gel", 0, 12, "", "position:absolute; left:1060px; top:260px; width:720px; height:260px; display:flex; align-items:center; gap:7px;", batang)}
{clip("mj-rumus", 2, 10, "kotak", "left:1060px; top:580px; width:720px;", '<h4>Kentongan Suara Digital</h4><p class="kode" style="font-size:24px; color:#ffd9c9; margin-top:6px;">f(k) = 1.875 + 125·k Hz, k = 0…15</p><p style="margin-top:10px;">16 nada, 4 bit tiap 100 ms, ditutup CRC-16 agar pesan rusak ditolak. Rentang 1.875–3.750 Hz masih jernih di corong toa.</p>')}
{hp("mj-h1", "hp-dengar.png", 1180, 118, 11.6, d - 11.6)}
{clip("mj-t2", 11.6, d - 11.6, "", "position:absolute; left:150px; top:640px; width:860px;", '<div class="poin"><div>Halaman Dengar kentongan bekerja tanpa internet setelah sekali dibuka</div><div>HP mendengar nada, lalu menampilkan kabar dan kode cek</div><div>Suara diolah di HP, tidak direkam dan tidak dikirim</div></div>')}
""", [
    masuk("#mj-t", 0.3),
    masuk("#mj-gel", 0.6, "opacity: 0", "opacity: 1", 0.4, "power2.out"),
    '    tl.fromTo(".bt", { scaleY: 0.2 }, { scaleY: 1, duration: 0.18, stagger: { each: 0.03, repeat: 23, yoyo: true }, ease: "sine.inOut", transformOrigin: "50% 50%" }, 0.8);',
    masuk("#mj-rumus", 2.4, "y: 40, opacity: 0", "y: 0, opacity: 1", 0.7),
    keluar("#mj-gel, #mj-rumus", 11.2, 0.4),
    masuk("#mj-h1", 11.8, "y: 140, opacity: 0"),
    masuk("#mj-t2 .poin div", 12.4, "x: -20, opacity: 0", "x: 0, opacity: 1, stagger: 1.8", 0.5),
    tutup(d),
])

# ================= 10. videotron =================
d = 15
adegan("videotron", d, f"""
    <div class="latar"></div>
{bab("vt-bab", d, "KANAL · VIDEOTRON BALAI DESA")}
{clip("vt-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1600px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Papan desa layar penuh, cukup dibuka di peramban</div><div class="sub" style="margin-top:10px; font-size:28px;">Kabar terakhir, level dari MAGMA, pengungsian, dan teks berjalan. Diperbarui otomatis tanpa login.</div>')}
    <div id="vt-tv" class="clip" data-start="0" data-duration="{d}" style="position:absolute; left:300px; top:340px; width:1320px; height:640px; border-radius:16px; background:#000; padding:16px; box-shadow:0 40px 90px rgba(0,0,0,0.6), inset 0 0 0 3px #3a4556;"><div style="position:relative; width:100%; height:100%; overflow:hidden; border-radius:6px;"><img id="vt-img" src="assets/pc-papan.png" alt="" style="position:absolute; left:0; top:0; width:100%;"></div></div>
{clip("vt-c", 6, d - 6, "chip", "left:1260px; top:930px;", "Alamat: <b>/papan/&lt;kecamatan&gt;</b>")}
""", [
    masuk("#vt-t", 0.3),
    masuk("#vt-tv", 0.8, "y: 80, opacity: 0, scale: 0.95", "y: 0, opacity: 1, scale: 1", 0.9),
    '    tl.to("#vt-img", { y: -120, duration: 9, ease: "sine.inOut" }, 3);',
    pop("#vt-c", 6.2),
    tutup(d),
])

# ================= 11. warga saat darurat =================
d = 18
LB = "position:absolute; width:390px; text-align:center; font-size:27px; font-weight:700; top:"
adegan("darurat", d, f"""
    <div class="latar"></div>
{bab("dr-bab", d, "WARGA · SAAT DARURAT")}
{clip("dr-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1620px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Melawan hoaks dan mencari keluarga</div>')}
{hp("dr-h1", "hp-cek.png", 150, 230, 0, d, 0.86)}
{hp("dr-h2", "hp-keluarga.png", 560, 230, 0, d, 0.86)}
{hp("dr-h3", "hp-wisata.png", 970, 230, 0, d, 0.86)}
{clip("dr-l1", 0, d, "", LB.replace("390px", "336px") + "975px; left:150px;", "Cek keaslian pesan")}
{clip("dr-l2", 0, d, "", LB.replace("390px", "336px") + "975px; left:560px;", "Cari keluarga")}
{clip("dr-l3", 0, d, "", LB.replace("390px", "336px") + "975px; left:970px;", "Wisatawan & pendaki")}
{clip("dr-x", 0, d, "", "position:absolute; left:1390px; top:260px; width:400px;", '<div class="poin" style="margin-top:0;"><div style="font-size:24px;">Kode cek dicocokkan dengan tanda tangan Ed25519 dan log transparansi berantai hash</div><div style="font-size:24px;">Keluarga hanya terlihat bila setuju saat check-in di posko</div><div style="font-size:24px;">QR per gunung untuk basecamp, tanpa akun</div></div>')}
""", [
    masuk("#dr-t", 0.2),
    masuk("#dr-h1, #dr-l1", 0.6, "y: 140, opacity: 0", "y: 0, opacity: 1", 0.8),
    masuk("#dr-h2, #dr-l2", 1.8, "y: 140, opacity: 0", "y: 0, opacity: 1", 0.8),
    masuk("#dr-h3, #dr-l3", 3.0, "y: 140, opacity: 0", "y: 0, opacity: 1", 0.8),
    masuk("#dr-x .poin div", 4.4, "x: 20, opacity: 0", "x: 0, opacity: 1, stagger: 2.4", 0.5),
    tutup(d),
])

# ================= 12. petugas: masuk dan ringkasan =================
d = 18
adegan("petugas", d, f"""
    <div class="latar"></div>
{bab("pt-bab", d, "PETUGAS · DASBOR KOMPUTER")}
{clip("pt-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1620px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Satu dasbor, lima peran</div><div class="sub" style="margin-top:8px; font-size:28px;">Operator BPBD, perangkat desa, petugas posko, pengamat, dan admin. Tiap peran hanya melihat wilayah dan menu tugasnya.</div>')}
{pc("pt-p1", "pc-masuk.png", 150, 300, 1000, 640, 0, 8.6)}
{pc("pt-p2", "pc-ops.png", 300, 300, 1320, 700, 8.2, d - 8.2)}
{clip("pt-c1", 1.4, 7, "chip", "left:1200px; top:420px; width:560px;", "Akun contoh untuk juri tersedia di halaman masuk, <b>tanpa kata sandi asli</b>")}
{clip("pt-c2", 9.4, d - 9.4, "chip", "left:150px; top:960px;", "<b>13 langkah</b> alur kerja, dari persiapan sampai pemulihan")}
""", [
    masuk("#pt-t", 0.2),
    masuk("#pt-p1", 0.6, "y: 80, opacity: 0", "y: 0, opacity: 1", 0.8),
    pop("#pt-c1", 1.6),
    keluar("#pt-p1, #pt-c1", 7.9, 0.4),
    masuk("#pt-p2", 8.4, "y: 80, opacity: 0, scale: 0.96", "y: 0, opacity: 1, scale: 1", 0.8),
    '    tl.to("#pt-p2-img", { y: -260, duration: 7, ease: "sine.inOut" }, 10);',
    pop("#pt-c2", 9.6),
    tutup(d),
])

# ================= 13. petugas: evakuasi =================
d = 30
LANGKAH = [("pc-zona.png", "Zona bahaya", "Zona resmi tidak pernah diganti. Zona kerja dari teks rekomendasi berstatus draf sampai disetujui BPBD."),
           ("pc-absen.png", "Absen evakuasi", "Saat zona berubah, sistem menghitung dusun, keluarga, dan warga rentan di dalam zona."),
           ("pc-jemput.png", "Jemput prioritas", "OR-Tools menyusun urutan jemput lansia, difabel, ibu hamil, dan anak per kendaraan."),
           ("pc-posko.png", "Posko dan check-in", "QR kartu keluarga, okupansi hijau, kuning, merah, dan saran pindah saat penuh."),
           ("pc-logistik.png", "Logistik", "Kebutuhan air, beras, dan selimut per pengungsian, diekspor CSV.")]
isi, skrip = [], [masuk("#ev-t", 0.2)]
for i, (src, j, k) in enumerate(LANGKAH):
    s = 1.0 + i * 5.8
    isi.append(pc(f"ev-p{i}", src, 760, 230, 1010, 680, s, 6.2 if i < 4 else d - s))
    isi.append(clip(f"ev-k{i}", s, 6.2 if i < 4 else d - s, "", "position:absolute; left:150px; top:360px; width:560px;",
                    f'<div style="font-size:26px; font-weight:800; color:{BARA};">LANGKAH {["1", "6", "7", "9", "10"][i]}</div><div style="font-size:54px; font-weight:800; margin-top:6px; letter-spacing:-0.02em;">{j}</div><div class="sub" style="font-size:29px;">{k}</div>'))
    skrip += [masuk(f"#ev-p{i}", s, "x: 140, opacity: 0", "x: 0, opacity: 1", 0.7), masuk(f"#ev-k{i}", s + 0.2)]
    if i < 4:
        skrip.append(keluar(f"#ev-p{i}, #ev-k{i}", s + 5.6, 0.4))
skrip.append(tutup(d))
adegan("evakuasi", d, f"""
    <div class="latar"></div>
{bab("ev-bab", d, "PETUGAS · EVAKUASI")}
{clip("ev-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1620px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Dari status naik sampai semua warga aman</div>')}
{chr(10).join(isi)}
""", skrip)

# ================= 14. petugas: estimasi ilmiah =================
d = 24
SAINS = [("pc-abu.png", "Sebaran abu", "VONA + angin Open-Meteo"), ("pc-lahar.png", "Pantauan lahar", "sungai OSM + prakiraan hujan"),
         ("pc-guncangan.png", "Guncangan gempa", "intensitas dari gempa MAGMA"), ("pc-rantai.png", "Rantai bahaya", "jaringan Bayes delapan simpul"),
         ("pc-gladi.png", "Gladi digital", "simulasi agen, waktu tiba 50/90/100%")]
isi, skrip = [], [masuk("#sn-t", 0.2)]
for i, (src, j, k) in enumerate(SAINS):
    s = 1.2 + i * 4.4
    dur = 4.8 if i < 4 else d - s
    isi.append(pc(f"sn-p{i}", src, 150, 260, 1060, 690, s, dur))
    isi.append(clip(f"sn-k{i}", s, dur, "", "position:absolute; left:1290px; top:400px; width:500px;",
                    f'<span class="label-est">ESTIMASI</span><div style="font-size:50px; font-weight:800; margin-top:16px; letter-spacing:-0.02em;">{j}</div><div class="sub" style="font-size:28px;">{k}</div>'))
    skrip += [masuk(f"#sn-p{i}", s, "y: 60, opacity: 0, scale: 0.97", "y: 0, opacity: 1, scale: 1", 0.6), masuk(f"#sn-k{i}", s + 0.2, "x: 30, opacity: 0", "x: 0, opacity: 1", 0.5)]
    if i < 4:
        skrip.append(keluar(f"#sn-p{i}, #sn-k{i}", s + 4.2, 0.35))
skrip.append(tutup(d))
adegan("sains", d, f"""
    <div class="latar"></div>
{bab("sn-bab", d, "PETUGAS · ESTIMASI ILMIAH")}
{clip("sn-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1620px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Alat bantu keputusan, bukan penentu status</div><div class="sub" style="margin-top:8px; font-size:27px;">Semua berlabel ESTIMASI dan tidak pernah menghasilkan level gunung api. Level hanya dari PVMBG.</div>')}
{chr(10).join(isi)}
""", skrip)

# ================= 15. efektivitas dan kepatuhan =================
d = 22
CEK = ["Uji langsung API MAGMA, 13 Des 2026: 69 gunung terbaca", "Enam jenis polling berhasil dalam kuota 50/menit dan 4.500/hari",
       "Peta resmi lewat proksi: 5,8 detik menjadi 0,007 detik dari cache", "Login maks 1x per jam, rahasia hanya di server",
       "Sumber, waktu, dan “bukan kanal resmi” di setiap tampilan", "Uji otomatis backend, 100 uji frontend, uji integrasi, dan pindai rahasia lulus"]
cek = "".join(f'<div class="ck" style="display:flex; gap:18px; align-items:flex-start; font-size:27px; line-height:1.3;"><span style="flex:none; width:38px; height:38px; border-radius:50%; background:#2e7d32; display:flex; align-items:center; justify-content:center; font-weight:800;">✓</span><span>{c}</span></div>' for c in CEK)
adegan("efektivitas", d, f"""
    <div class="latar"></div>
{bab("ef-bab", d, "EFEKTIVITAS & KEPATUHAN")}
{clip("ef-t", 0, d, "", "position:absolute; left:150px; top:118px; width:1100px;", '<div style="font-size:54px; font-weight:800; letter-spacing:-0.02em;">Diuji dengan data MAGMA sungguhan</div>')}
{clip("ef-cek", 0, d, "", "position:absolute; left:150px; top:250px; width:960px; display:flex; flex-direction:column; gap:26px;", cek)}
{hp("ef-h", "hp-dampak.png", 1280, 118, 0, d)}
{clip("ef-c", 13, d - 13, "chip", "left:150px; top:900px;", "Ukuran keberhasilan: <b>dari MAGMA terbit sampai warga menerima</b>")}
""", [
    masuk("#ef-t", 0.2),
    masuk(".ck", 0.9, "x: -30, opacity: 0", "x: 0, opacity: 1, stagger: 1.5", 0.5),
    masuk("#ef-h", 0.6, "y: 140, opacity: 0"),
    pop("#ef-c", 13.2),
    tutup(d),
])

# ================= 16. penutup =================
d = 13
adegan("penutup", d, f"""
    <div id="pn-foto" class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:-50px; background:url(assets/desa-abu-merapi.jpg) center/cover;"></div>
    <div class="clip" data-start="0" data-duration="{d}" style="position:absolute; inset:0; background:linear-gradient(0deg, rgba(32,40,53,0.96) 18%, rgba(32,40,53,0.66) 100%);"></div>
{clip("pn-t", 0, d, "", "position:absolute; left:150px; top:210px; width:1600px;", f'<div style="display:flex; align-items:center; gap:30px;"><img src="assets/mark-terang.png" alt="" style="width:120px; height:120px; object-fit:contain;"><div style="font-size:96px; font-weight:800; letter-spacing:-0.03em;">Gethok Tular</div></div><div style="margin-top:22px; font-size:46px; line-height:1.3;">Kabar resmi, sampai <span style="color:{BARA}; font-weight:700;">rumah terakhir</span>.</div>')}
{clip("pn-url", 0, d, "", "position:absolute; left:150px; top:600px; width:1600px; font-size:32px; line-height:1.6;", '<div>Demo: <b>ayamedayoo.github.io/gethok-tular</b></div><div>Kode sumber: <b>github.com/ayamedayoo/gethok-tular</b></div>')}
{clip("pn-sumber", 0, d, "", "position:absolute; left:150px; top:830px; width:1600px; font-size:26px; line-height:1.5; color:rgba(255,255,255,0.85);", "Sumber data: MAGMA Indonesia, PVMBG. Gethok Tular bukan kanal peringatan resmi PVMBG.<br>Video memakai data contoh. Foto: AusAID/Jeong Park, CC BY 2.0.")}
""", [
    '    tl.fromTo("#pn-foto", { scale: 1.08 }, { scale: 1.0, duration: 13, ease: "none" }, 0);',
    masuk("#pn-t", 0.4, "y: 40, opacity: 0, filter: 'blur(8px)'", "y: 0, opacity: 1, filter: 'blur(0px)'", 0.9),
    masuk("#pn-url", 1.8),
    masuk("#pn-sumber", 3.0, "y: 30, opacity: 0", "y: 0, opacity: 1", 0.6),
    keluar("#root", d - 1.2, 1.0),
])

# ================= index =================
mulai, host, waktu = 0.0, [], []
for cid, dur in ADEGAN:
    host.append(f'      <div id="{cid}" data-composition-id="{cid}" data-composition-src="compositions/{cid}.html" data-start="{mulai}" '
                f'data-duration="{dur}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>')
    waktu.append({"id": cid, "mulai": mulai, "durasi": dur})
    mulai += dur
total = mulai
(P / "adegan.json").write_text(json.dumps(waktu, indent=1), encoding="utf-8")
(P / "index.html").write_text(f"""<!doctype html>
<html lang="id">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: {NAVY}; }}
      #root {{ width: 100%; height: 100%; font-family: 'Outfit', sans-serif; }}
      .label-demo {{ position: absolute; z-index: 100; top: 36px; right: 52px; padding: 12px 20px; border-radius: 16px; background: {NAVY}; border: 2px solid {BARA}; color: #fff; font: 700 25px 'Outfit', sans-serif; letter-spacing: 0.04em; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
{chr(10).join(host)}
      <audio id="suara-latar" src="assets/latar.wav" data-start="0" data-duration="{total}" data-track-index="2"></audio>
      <div class="label-demo">DEMO · DATA CONTOH</div>
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
""", encoding="utf-8")
print("total", total, "detik,", len(ADEGAN), "adegan")
