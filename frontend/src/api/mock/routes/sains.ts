/**
 * DATA CONTOH modul "Sains & estimasi". Angka dihitung ringan di browser supaya formulir what-if
 * dan bukti Bayes memberi hasil yang konsisten, tetapi BUKAN keluaran model backend dan BUKAN
 * informasi resmi PVMBG. Tidak ada route yang memprediksi status/level gunung api.
 */
import type { LineString, Polygon } from 'geojson'
import type {
  AbuKecamatan,
  AbuResult,
  GuncanganKecamatan,
  GuncanganResult,
  HeliResult,
  HeliSinyal,
  KelasAbu,
  LaharLevel,
  LaharResult,
  RantaiResult,
  SarResult,
} from '../../sains'
import { MERAPI, VOLCANOES } from '../data/volcanoes'
import { attribution, fail, hoursAgo, minutesAgo, type MockResponse } from '../http'
import type { MockRoute } from '../router'

const LABEL_ABU = 'ESTIMASI — bukan informasi resmi PVMBG'
const LABEL_GEMPA = 'ESTIMASI guncangan — bukan informasi resmi PVMBG/BMKG'
const LABEL_BAYES =
  'ESTIMASI risiko berantai — bukan informasi resmi PVMBG/BPBD; CPT adalah asumsi yang perlu kalibrasi BPBD'
const LABEL_HELI =
  'Jumlah sinyal terdeteksi otomatis dari gambar helicorder — bukan klasifikasi gempa resmi PVMBG'
const OPEN_METEO = {
  source: 'Open-Meteo (open-meteo.com)',
  license: 'CC BY 4.0',
  license_url: 'https://creativecommons.org/licenses/by/4.0/',
  url: 'https://open-meteo.com',
}

function sainsOk<T>(data: T, extra: Record<string, unknown> = {}): MockResponse {
  return { status: 200, body: { data, attribution: { ...attribution(hoursAgo(1)), ...extra }, simulated: false } }
}

// ---------------- kecamatan sekitar Merapi (titik referensi mendekati lokasi sebenarnya) ----------------
type Kec = [id: string, nama: string, kabupaten: string, lat: number, lng: number]
const KECAMATAN: Kec[] = [
  ['3404170', 'Cangkringan', 'Sleman', -7.6603, 110.4612],
  ['3404160', 'Pakem', 'Sleman', -7.6672, 110.4199],
  ['3404150', 'Turi', 'Sleman', -7.6516, 110.3786],
  ['3404110', 'Ngemplak', 'Sleman', -7.7061, 110.4436],
  ['3310010', 'Kemalang', 'Klaten', -7.6187, 110.5232],
  ['3310020', 'Manisrenggo', 'Klaten', -7.6766, 110.5153],
  ['3310030', 'Karangnongko', 'Klaten', -7.6738, 110.5585],
  ['3310110', 'Jatinom', 'Klaten', -7.6143, 110.6087],
  ['3310120', 'Tulung', 'Klaten', -7.5843, 110.5928],
  ['3309010', 'Selo', 'Boyolali', -7.5023, 110.4597],
  ['3309030', 'Cepogo', 'Boyolali', -7.5177, 110.5371],
  ['3309050', 'Musuk', 'Boyolali', -7.5638, 110.5603],
  ['3309060', 'Mojosongo', 'Boyolali', -7.5401, 110.6145],
  ['3308130', 'Dukun', 'Magelang', -7.5457, 110.3554],
  ['3308120', 'Srumbung', 'Magelang', -7.5772, 110.3304],
  ['3308140', 'Sawangan', 'Magelang', -7.4988, 110.3661],
]

const toRad = (d: number) => (d * Math.PI) / 180
function offsetKm(lat: number, lng: number, lat2: number, lng2: number) {
  const dx = (lng2 - lng) * 111.32 * Math.cos(toRad(lat))
  const dy = (lat2 - lat) * 110.574
  return { dx, dy, d: Math.hypot(dx, dy) }
}
const ARAH = ['utara', 'timur laut', 'timur', 'tenggara', 'selatan', 'barat daya', 'barat', 'barat laut']
function arah(dx: number, dy: number) {
  const deg = ((Math.atan2(dx, dy) * 180) / Math.PI + 360) % 360
  return ARAH[Math.floor((deg + 22.5) / 45) % 8]
}

// ---------------- abu ----------------
/** Elips searah angin (arah tujuan, derajat dari utara) mulai dari puncak. */
function plume(lat: number, lng: number, bearing: number, lengthKm: number, widthKm: number, from = 0): Polygon {
  const ring: [number, number][] = []
  const b = toRad(bearing)
  const ux = Math.sin(b)
  const uy = Math.cos(b)
  const center = from + lengthKm / 2
  for (let i = 0; i <= 48; i++) {
    const t = (i / 48) * 2 * Math.PI
    const along = center + (lengthKm / 2) * Math.cos(t)
    const across = (widthKm / 2) * Math.sin(t) * Math.min(1, 0.35 + along / lengthKm)
    const x = along * ux + across * uy
    const y = along * uy - across * ux
    ring.push([+(lng + x / (111.32 * Math.cos(toRad(lat)))).toFixed(5), +(lat + y / 110.574).toFixed(5)])
  }
  return { type: 'Polygon', coordinates: [ring] }
}

function inPlume(dx: number, dy: number, bearing: number, lengthKm: number, widthKm: number) {
  const b = toRad(bearing)
  const along = dx * Math.sin(b) + dy * Math.cos(b)
  const across = dx * Math.cos(b) - dy * Math.sin(b)
  if (along < 0 || along > lengthKm) return false
  const half = (widthKm / 2) * Math.min(1, 0.35 + along / lengthKm)
  const a = (along - lengthKm / 2) / (lengthKm / 2)
  return a * a + (across / half) ** 2 <= 1
}

export function abuResult(hours: number): AbuResult {
  const bearing = 102 // angin baratan Desember: abu cenderung ke timur-tenggara
  const issued = hoursAgo(1.5)
  const speedKmH = 22
  const scale = Math.min(hours, 6) / 6
  const kelas: [KelasAbu, number, number][] = [
    ['tipis', 34 * scale + 8, 20],
    ['sedang', 20 * scale + 5, 11],
    ['tebal', 9 * scale + 3, 5],
  ]
  const features = kelas.map(([k, len, wid], i) => ({
    type: 'Feature' as const,
    geometry: plume(MERAPI.lat, MERAPI.lng, bearing, len, wid),
    properties: {
      kelas: k,
      ambang_relatif: [0.05, 0.25, 0.6][i],
      keterangan: `Endapan relatif ${k === 'tebal' ? 'paling tebal' : k} dibanding area terberat pada estimasi ini`,
      tiba_paling_awal_jam: +(0.15 + i * 0.05).toFixed(2),
      label: LABEL_ABU,
    },
  }))
  const kecamatan: AbuKecamatan[] = []
  for (const [id, nama, kab, lat, lng] of KECAMATAN) {
    const { dx, dy, d } = offsetKm(MERAPI.lat, MERAPI.lng, lat, lng)
    const hit = [...kelas].reverse().find(([, len, wid]) => inPlume(dx, dy, bearing, len, wid))
    if (!hit) continue
    const jam = +(d / speedKmH + 0.1).toFixed(2)
    kecamatan.push({
      id,
      nama: nama.toUpperCase(),
      kabupaten: kab.toUpperCase(),
      kelas: hit[0],
      perkiraan_tiba_jam: jam,
      perkiraan_tiba_utc: new Date(new Date(issued).getTime() + jam * 3_600_000).toISOString(),
      jarak_km: +d.toFixed(1),
      arah_dari_gunung: arah(dx, dy),
    })
  }
  kecamatan.sort((a, b) => (a.perkiraan_tiba_jam ?? 1e9) - (b.perkiraan_tiba_jam ?? 1e9))
  return {
    label: LABEL_ABU,
    vona: {
      noticenumber: '2026MER23',
      uuid: null,
      gunung: 'Merapi',
      kode_gunung: 'MER',
      issued_utc: issued,
      vas: 'ORANGE',
      deskripsi: 'Contoh VONA: abu vulkanik teramati setinggi ±2000 m di atas puncak, condong ke timur.',
      magma_url: null,
    },
    kolom_abu: {
      puncak_m_dpl: 4930,
      elevasi_kawah_m: 2930,
      sumber: 'vona',
      catatan: null,
    },
    waktu_mulai_utc: issued,
    waktu_akhir_utc: new Date(new Date(issued).getTime() + hours * 3_600_000).toISOString(),
    jam: hours,
    angin: {
      sumber: OPEN_METEO.source,
      lisensi: OPEN_METEO.license,
      lapisan_hpa: [850, 700, 600, 500],
      diambil_pada: minutesAgo(12),
    },
    fraksi_massa_mengendap: 0.874,
    footprint: { type: 'FeatureCollection', features },
    kecamatan,
    catatan: [
      'Model partikel Lagrangian (puff Gaussian) dengan adveksi angin Open-Meteo, difusi horizontal, dan kecepatan jatuh tetap per kelas butir.',
      'Kelas tipis/sedang/tebal relatif terhadap endapan terberat pada estimasi ini, bukan ketebalan dalam mm.',
      'Angin dari satu titik (lokasi gunung), dianggap seragam secara horizontal; topografi dan hujan diabaikan.',
      'Estimasi ini tidak menyatakan atau memprediksi status/level gunung api; rujuk MAGMA Indonesia (PVMBG).',
    ],
    peringatan: ['Data contoh: VONA dan angin di halaman ini bukan data asli.'],
  }
}

// ---------------- guncangan ----------------
const ROMAWI = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X']
const DESKRIPSI = [
  'Tidak terasa',
  'Dirasakan sedikit orang yang diam',
  'Dirasakan di dalam rumah, getaran ringan',
  'Dirasakan banyak orang, jendela/pintu berderik',
  'Dirasakan hampir semua orang, benda kecil bergeser',
  'Dirasakan semua orang, plester dinding retak',
  'Kerusakan ringan pada bangunan baik, sedang pada bangunan buruk',
  'Kerusakan berarti pada bangunan biasa',
  'Kerusakan besar, bangunan bergeser dari fondasi',
  'Banyak bangunan rusak berat',
]

/** Perkiraan AWW12 (jarak hiposenter) yang disederhanakan untuk data contoh. */
function mmiAt(mag: number, rhyp: number) {
  const rm = -0.209 + 2.042 * Math.exp(mag - 5)
  let v = 2.085 + 1.428 * mag - 1.402 * Math.log(Math.sqrt(rhyp * rhyp + rm * rm))
  if (rhyp > 50) v += 0.078 * Math.log(rhyp / 50)
  return v
}

export function guncanganResult(ev: {
  mag: number
  depth: number
  lat: number
  lng: number
  lokasi: string
  waktu: string | null
  id: string | null
  amp: number
  mode: 'laporan_magma' | 'what_if'
}): GuncanganResult {
  const rows: GuncanganKecamatan[] = KECAMATAN.map(([id, nama, kab, lat, lng]) => {
    const { d } = offsetKm(ev.lat, ev.lng, lat, lng)
    const rhyp = Math.hypot(d, ev.depth)
    const value = Math.max(1, mmiAt(ev.mag, rhyp) + ev.amp)
    const k = Math.min(10, Math.max(1, Math.round(value)))
    return {
      region_id: id,
      nama: nama.toUpperCase(),
      parent_id: id.slice(0, 4),
      lat,
      lng,
      mmi: k,
      mmi_romawi: ROMAWI[k - 1],
      mmi_nilai: +value.toFixed(2),
      mmi_sigma: 0.82,
      deskripsi: `${DESKRIPSI[k - 1]} (kabupaten ${kab})`,
      jarak_episenter_km: +d.toFixed(1),
      jarak_hiposenter_km: +rhyp.toFixed(1),
      di_luar_rentang_valid: rhyp > 300 || ev.mag < 5 || ev.mag > 7.9,
    }
  }).sort((a, b) => b.mmi_nilai - a.mmi_nilai || a.jarak_hiposenter_km - b.jarak_hiposenter_km)
  const catatan: string[] = []
  if (ev.mag < 5 || ev.mag > 7.9) catatan.push('Magnitudo di luar rentang kalibrasi IPE (5.0-7.9); hasil ekstrapolasi.')
  if (ev.depth > 70) catatan.push('Gempa menengah/dalam; IPE kerak aktif dangkal cenderung kurang tepat untuk gempa intraslab.')
  if (ev.amp) catatan.push(`Amplifikasi tapak +${ev.amp} MMI adalah asumsi operator, bukan bagian IPE.`)
  return {
    label: LABEL_GEMPA,
    mode: ev.mode,
    gempa: {
      id: ev.id,
      magnitudo: ev.mag,
      kedalaman_km: ev.depth,
      lat: ev.lat,
      lng: ev.lng,
      waktu: ev.waktu,
      zona_waktu: ev.waktu ? 'WIB' : null,
      lokasi: ev.lokasi,
    },
    metode: {
      model: 'Allen, Wald & Worden (2012), versi jarak hiposenter',
      judul: 'Intensity attenuation for active crustal regions',
      jurnal: 'Journal of Seismology 16(3): 409-433',
      amplifikasi_mmi: ev.amp,
    },
    catatan,
    kecamatan: rows,
    geojson: {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          geometry: { type: 'Point', coordinates: [ev.lng, ev.lat] },
          properties: { jenis: 'episenter', magnitudo: ev.mag, kedalaman_km: ev.depth },
        },
        ...rows.map((r) => ({
          type: 'Feature' as const,
          geometry: { type: 'Point' as const, coordinates: [r.lng, r.lat] },
          properties: { jenis: 'kecamatan', region_id: r.region_id, mmi: r.mmi, label: LABEL_GEMPA },
        })),
      ],
    },
  }
}

// ---------------- rantai Bayes (CPT sama dengan backend/app/sains/bayes.py) ----------------
type Spec = { label: string; states: string[]; parents: string[]; table: Record<string, number[]> | null }
const CPT: Record<string, Spec> = {
  aktivitas_gunung: {
    label: 'Tingkat aktivitas gunung api (status resmi MAGMA)',
    states: ['normal_waspada', 'siaga', 'awas'],
    parents: [],
    table: null,
  },
  hujan_lebat: { label: 'Hujan lebat di lereng (prakiraan)', states: ['tidak', 'ya'], parents: [], table: { '': [0.65, 0.35] } },
  okupansi_pengungsian: {
    label: 'Okupansi pengungsian saat ini (rendah <70%, sedang 70-90%, tinggi >90%)',
    states: ['rendah', 'sedang', 'tinggi'],
    parents: [],
    table: { '': [0.6, 0.3, 0.1] },
  },
  hujan_abu: {
    label: 'Hujan abu di permukiman',
    states: ['tidak', 'tipis', 'tebal'],
    parents: ['aktivitas_gunung'],
    table: { normal_waspada: [0.9, 0.09, 0.01], siaga: [0.55, 0.35, 0.1], awas: [0.25, 0.45, 0.3] },
  },
  lahar: {
    label: 'Lahar di alur sungai berhulu di gunung',
    states: ['tidak', 'ya'],
    parents: ['aktivitas_gunung', 'hujan_lebat'],
    table: {
      'normal_waspada|tidak': [0.99, 0.01],
      'normal_waspada|ya': [0.95, 0.05],
      'siaga|tidak': [0.97, 0.03],
      'siaga|ya': [0.7, 0.3],
      'awas|tidak': [0.92, 0.08],
      'awas|ya': [0.45, 0.55],
    },
  },
  jalan_putus: {
    label: 'Jalan/jembatan jalur evakuasi terputus',
    states: ['tidak', 'ya'],
    parents: ['lahar', 'hujan_lebat'],
    table: { 'tidak|tidak': [0.98, 0.02], 'tidak|ya': [0.92, 0.08], 'ya|tidak': [0.6, 0.4], 'ya|ya': [0.4, 0.6] },
  },
  pengungsian_penuh: {
    label: 'Tempat pengungsian kelebihan kapasitas',
    states: ['tidak', 'ya'],
    parents: ['aktivitas_gunung', 'okupansi_pengungsian'],
    table: {
      'normal_waspada|rendah': [0.99, 0.01],
      'normal_waspada|sedang': [0.95, 0.05],
      'normal_waspada|tinggi': [0.6, 0.4],
      'siaga|rendah': [0.95, 0.05],
      'siaga|sedang': [0.75, 0.25],
      'siaga|tinggi': [0.25, 0.75],
      'awas|rendah': [0.85, 0.15],
      'awas|sedang': [0.5, 0.5],
      'awas|tinggi': [0.08, 0.92],
    },
  },
  evakuasi_terlambat: {
    label: 'Evakuasi terlambat (melebihi waktu target)',
    states: ['tidak', 'ya'],
    parents: ['jalan_putus', 'hujan_abu', 'pengungsian_penuh'],
    table: {
      'tidak|tidak|tidak': [0.95, 0.05],
      'tidak|tidak|ya': [0.85, 0.15],
      'tidak|tipis|tidak': [0.9, 0.1],
      'tidak|tipis|ya': [0.78, 0.22],
      'tidak|tebal|tidak': [0.75, 0.25],
      'tidak|tebal|ya': [0.6, 0.4],
      'ya|tidak|tidak': [0.65, 0.35],
      'ya|tidak|ya': [0.5, 0.5],
      'ya|tipis|tidak': [0.55, 0.45],
      'ya|tipis|ya': [0.4, 0.6],
      'ya|tebal|tidak': [0.4, 0.6],
      'ya|tebal|ya': [0.25, 0.75],
    },
  },
}
const FAILURE: Record<string, string> = {
  hujan_abu: 'tebal',
  lahar: 'ya',
  jalan_putus: 'ya',
  pengungsian_penuh: 'ya',
  evakuasi_terlambat: 'ya',
  hujan_lebat: 'ya',
}

function product(lists: string[][]): string[][] {
  return lists.reduce<string[][]>((acc, l) => acc.flatMap((a) => l.map((x) => [...a, x])), [[]])
}

export function infer(evidence: Record<string, string>) {
  const nodes = Object.keys(CPT)
  const free = nodes.filter((n) => !(n in evidence))
  const query = free.filter((n) => CPT[n].table)
  const acc: Record<string, number[]> = Object.fromEntries(query.map((q) => [q, CPT[q].states.map(() => 0)]))
  let total = 0
  for (const combo of product(free.map((n) => CPT[n].states))) {
    const assign: Record<string, string> = { ...evidence }
    free.forEach((n, i) => (assign[n] = combo[i]))
    let w = 1
    for (const n of nodes) {
      const s = CPT[n]
      if (!s.table) continue
      w *= s.table[s.parents.map((p) => assign[p]).join('|')][s.states.indexOf(assign[n])]
    }
    total += w
    for (const q of query) acc[q][CPT[q].states.indexOf(assign[q])] += w
  }
  return Object.fromEntries(
    query.map((q) => [q, Object.fromEntries(CPT[q].states.map((s, i) => [s, acc[q][i] / total]))]),
  ) as Record<string, Record<string, number>>
}

const round = (d: Record<string, number>) =>
  Object.fromEntries(Object.entries(d).map(([k, v]) => [k, +v.toFixed(4)]))

export function rantaiResult(body: Record<string, unknown>): MockResponse {
  const code = String(body.volcano_code ?? '').toUpperCase()
  const v = VOLCANOES.find((x) => x.code === code)
  if (!v) return fail(404, 'not_found', 'gunung tidak ditemukan')
  const extra = (body.bukti_tambahan ?? {}) as Record<string, string>
  if ('aktivitas_gunung' in extra)
    return fail(422, 'invalid', 'aktivitas_gunung hanya diambil dari status resmi MAGMA, tidak bisa diisi')
  const level = v.level
  const evidence: Record<string, string> = {
    aktivitas_gunung: level <= 2 ? 'normal_waspada' : level === 3 ? 'siaga' : 'awas',
  }
  const hujan = typeof body.prakiraan_hujan === 'string' ? body.prakiraan_hujan : ''
  if (hujan) evidence.hujan_lebat = hujan === 'lebat' || hujan === 'sangat_lebat' ? 'ya' : 'tidak'
  const app = { kapasitas: 1000, terisi: 569, okupansi_pct: 56.9, jumlah_pengungsian: 3 }
  const pct = typeof body.okupansi_pct === 'number' ? body.okupansi_pct : app.okupansi_pct
  evidence.okupansi_pengungsian = pct > 90 ? 'tinggi' : pct >= 70 ? 'sedang' : 'rendah'
  for (const [n, s] of Object.entries(extra)) {
    if (!CPT[n]?.states.includes(s)) return fail(422, 'invalid', `keadaan ${s} tidak sah untuk ${n}`)
    evidence[n] = s
  }
  const post = infer(evidence)
  const base = infer({ aktivitas_gunung: evidence.aktivitas_gunung })
  const posterior = Object.fromEntries(
    Object.entries(post).map(([n, d]) => [
      n,
      { label: CPT[n].label, peluang: round(d), hanya_level_resmi: round(base[n] ?? d) },
    ]),
  )
  const ranking = Object.entries(post)
    .filter(([n]) => FAILURE[n])
    .map(([n, d]) => ({ simpul: n, keadaan_gagal: FAILURE[n], peluang: +d[FAILURE[n]].toFixed(4), label: CPT[n].label }))
    .sort((a, b) => b.peluang - a.peluang)
    .map((r, i) => ({ ...r, peringkat: i + 1 }))
  const data: RantaiResult = {
    label: LABEL_BAYES,
    bukti: evidence,
    posterior,
    titik_paling_mungkin_gagal: ranking,
    cpt: Object.fromEntries(
      Object.entries(CPT).map(([n, s]) => [
        n,
        { parents: s.parents, states: s.states, table: s.table, ...(s.table ? {} : { hanya_bukti: true }) },
      ]),
    ),
    metode: 'inferensi eksak enumerasi penuh; CPT asumsi, kalibrasi BPBD',
    bukti_resmi: {
      volcano_code: v.code,
      nama: v.name,
      level: v.level,
      status_text: v.level_text,
      level_since: v.status_since,
      sumber: 'MAGMA Indonesia, PVMBG (status resmi, dipakai sebagai bukti saja)',
    },
    okupansi_aplikasi: typeof body.okupansi_pct === 'number' ? null : app,
    okupansi_pct_dipakai: pct,
  }
  return sainsOk(data)
}

// ---------------- helicorder ----------------
/** Pseudo-acak deterministik supaya hasil contoh stabil antarmuat. */
function rng(seed: number) {
  let s = seed >>> 0
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0
    return s / 2 ** 32
  }
}

export function heliResult(seed: number, menitPerBaris = 30): HeliResult {
  const rand = rng(seed)
  const baris = 24
  const totalMenit = baris * menitPerBaris
  const sinyal: HeliSinyal[] = []
  let t = rand() * 12
  while (t < totalMenit - 2) {
    const durasi = rand() < 0.75 ? 8 + rand() * 30 : 60 + rand() * 140
    const amp = 0.12 + rand() * 0.8
    sinyal.push({
      mulai_menit: +t.toFixed(2),
      selesai_menit: +(t + durasi / 60).toFixed(2),
      durasi_detik: +durasi.toFixed(1),
      baris: Math.floor(t / menitPerBaris),
      amplitudo_maks_px: +(amp * 22).toFixed(1),
      amplitudo_relatif: +amp.toFixed(3),
      kelas_durasi_heuristik: durasi < 45 ? 'pendek' : 'panjang',
    })
    t += 4 + rand() * 34
  }
  const nJam = Math.ceil(totalMenit / 60)
  const perJam = Array.from({ length: nJam }, () => 0)
  for (const s of sinyal) perJam[Math.min(nJam - 1, Math.floor(s.mulai_menit / 60))]++
  return {
    label: LABEL_HELI,
    jumlah_sinyal: sinyal.length,
    per_jam: perJam.map((jumlah, jam_ke) => ({ jam_ke, jumlah })),
    sinyal,
    meta: {
      lebar_px: 1200,
      tinggi_px: 900,
      jumlah_baris: baris,
      baris_terdeteksi: baris,
      durasi_gambar_menit: totalMenit,
      detik_per_px: +((menitPerBaris * 60) / 1100).toFixed(3),
    },
    catatan: [
      'Waktu dihitung dari awal gambar (baris teratas) dengan asumsi menit per baris yang diberikan.',
      'Kelas durasi (pendek/panjang) adalah heuristik dari lebar sinyal pada gambar, bukan jenis gempa.',
      'Hasil otomatis dari citra; bukan informasi tingkat aktivitas gunung api.',
    ],
  }
}

// ---------------- lahar ----------------
const LABEL_LAHAR = 'ESTIMASI — bukan informasi resmi PVMBG/BPPTKG'
const LAHAR_LABEL: Record<LaharLevel, string> = {
  pantau: 'Pantau',
  waspadai_lahar: 'Waspadai lahar',
  jauhi_sungai: 'Jauhi sungai',
}
const LAHAR_ADVICE: Record<LaharLevel, string> = {
  pantau: 'Hujan yang diprakirakan masih di bawah ambang. Tetap pantau kabar BPBD dan BPPTKG.',
  waspadai_lahar: 'Hujan di hulu mendekati ambang pemicu lahar. Hindari beraktivitas di alur dan bantaran sungai.',
  jauhi_sungai:
    'Hujan di hulu melewati ambang pemicu lahar menurut literatur. Jauhi alur, bantaran, dan jembatan rendah di sungai ini; ikuti arahan BPBD.',
}
type River = [name: string, bearing: number, mm1h: number, kec: string[]]
const RIVERS: River[] = [
  ['Kali Gendol', 165, 1.0, ['3404170']],
  ['Kali Opak', 178, 0.8, ['3404170', '3404110']],
  ['Kali Woro', 128, 0.7, ['3310010', '3310020']],
  ['Kali Kuning', 190, 0.45, ['3404160']],
  ['Kali Boyong', 200, 0.4, ['3404160', '3404150']],
  ['Kali Krasak', 228, 0.3, ['3404150', '3308120']],
  ['Kali Putih', 252, 0.25, ['3308120']],
  ['Kali Pabelan', 292, 0.2, ['3308130', '3308140']],
  ['Kali Apu', 20, 0.15, ['3309010']],
]

function riverLine(bearing: number, km: number, bend: number): LineString {
  const coords: [number, number][] = []
  for (let i = 0; i <= 12; i++) {
    const d = 1.5 + (km * i) / 12
    const b = toRad(bearing + bend * Math.sin((i / 12) * Math.PI))
    coords.push([
      +(MERAPI.lng + (d * Math.sin(b)) / (111.32 * Math.cos(toRad(MERAPI.lat)))).toFixed(5),
      +(MERAPI.lat + (d * Math.cos(b)) / 110.574).toFixed(5),
    ])
  }
  return { type: 'LineString', coordinates: coords }
}

export function laharResult(hours: number): LaharResult {
  const th = { hourly_mm: 20, two_hour_mm: 30, accumulated_mm: 40 }
  const kecName = (id: string) => KECAMATAN.find((k) => k[0] === id)
  const agg = new Map<string, LaharResult['districts'][number]>()
  const rank: Record<LaharLevel, number> = { pantau: 0, waspadai_lahar: 1, jauhi_sungai: 2 }
  const features = RIVERS.map(([name, bearing, f, kec], i) => {
    const mx = +(34 * f * Math.min(1, 0.5 + hours / 12)).toFixed(1)
    const mx2 = +(mx * 1.55).toFixed(1)
    const acc = +(mx * Math.min(hours, 6) * 0.48).toFixed(1)
    const reasons: string[] = []
    let level: LaharLevel = 'pantau'
    if (mx2 >= th.two_hour_mm) {
      level = 'jauhi_sungai'
      reasons.push(`hujan 2 jam hingga ${mx2} mm (ambang ${th.two_hour_mm} mm/2 jam)`)
    }
    if (acc >= th.accumulated_mm) {
      level = 'jauhi_sungai'
      reasons.push(`akumulasi ${acc} mm (ambang ${th.accumulated_mm} mm)`)
    }
    if (mx >= th.hourly_mm) {
      if (level !== 'jauhi_sungai') level = 'waspadai_lahar'
      reasons.push(`intensitas hingga ${mx} mm/jam (ambang ${th.hourly_mm} mm/jam)`)
    }
    const peak = hoursAgo(-(2 + (i % 3)))
    const near =
      level === 'pantau'
        ? []
        : kec.map((id, j) => {
            const k = kecName(id)!
            const cur = agg.get(id)
            if (!cur) agg.set(id, { id, name: k[1].toUpperCase(), parent_id: id.slice(0, 4), level, level_label: LAHAR_LABEL[level], rivers: [name] })
            else {
              if (rank[level] > rank[cur.level]) Object.assign(cur, { level, level_label: LAHAR_LABEL[level] })
              cur.rivers.push(name)
            }
            return { id, name: k[1].toUpperCase(), parent_id: id.slice(0, 4), distance_km: +(0.4 + j * 0.9).toFixed(2) }
          })
    return {
      type: 'Feature' as const,
      geometry: riverLine(bearing, 16 + (i % 3) * 3, i % 2 ? 6 : -5),
      properties: {
        id: `way/${41000 + i}`,
        name,
        kind: 'river',
        upstream_distance_km: 3,
        level,
        level_label: LAHAR_LABEL[level],
        advice: LAHAR_ADVICE[level],
        max_intensity_mm_per_h: mx,
        accumulated_mm: acc,
        max_2h_mm: mx2,
        peak_at: peak,
        window: level === 'pantau' ? null : { start: hoursAgo(-1), end: hoursAgo(-(3 + (i % 3))) },
        reasons,
        districts: near,
      },
    }
  }).sort((a, b) => rank[b.properties.level] - rank[a.properties.level] || b.properties.max_2h_mm - a.properties.max_2h_mm)
  const summary = { pantau: 0, waspadai_lahar: 0, jauhi_sungai: 0 } as Record<LaharLevel, number>
  features.forEach((f) => summary[f.properties.level]++)
  return {
    label: LABEL_LAHAR,
    volcano: { code: MERAPI.code, name: MERAPI.name, lat: MERAPI.lat, lng: MERAPI.lng },
    hours,
    levels: (['pantau', 'waspadai_lahar', 'jauhi_sungai'] as LaharLevel[]).map((l) => ({ level: l, label: LAHAR_LABEL[l], advice: LAHAR_ADVICE[l] })),
    summary,
    thresholds: {
      ...th,
      source:
        'Syarifuddin (2018), disertasi Kobe University (merangkum Lavigne dkk. 2000b; Fitriyadi 2013; garis kritis Tr = 0,143 D).',
      note: 'Ambang literatur dari data penakar/radar diterapkan pada prakiraan model Open-Meteo: asumsi, perlu kalibrasi BPBD/BPPTKG.',
    },
    rivers: { type: 'FeatureCollection', features },
    districts: [...agg.values()].sort((a, b) => rank[b.level] - rank[a.level] || a.name.localeCompare(b.name)),
    status_note:
      'Estimasi ini tidak mengubah atau meramal status gunung api. Status resmi tetap mengikuti PVMBG; informasi lahar resmi dari BPPTKG dan BPBD setempat.',
    attribution:
      'Sungai: © OpenStreetMap contributors (ODbL). Hujan: Open-Meteo.com (CC BY 4.0). Koordinat gunung: MAGMA Indonesia, PVMBG.',
  }
}

// ---------------- SAR Sentinel-1 ----------------
const LABEL_SAR = 'ESTIMASI perubahan permukaan dari citra radar — perlu verifikasi lapangan, bukan informasi resmi PVMBG'
const COPERNICUS = {
  source: 'Copernicus Sentinel-1 (ESA/Uni Eropa) via Microsoft Planetary Computer',
  license: 'Lisensi data Copernicus Sentinel (bebas dan terbuka); produk RTC Planetary Computer CC BY 4.0',
  url: 'https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc',
}

function blob(lat: number, lng: number, rx: number, ry: number, rot: number): Polygon {
  const ring: [number, number][] = []
  for (let i = 0; i <= 24; i++) {
    const t = (i / 24) * 2 * Math.PI
    const wob = 1 + 0.18 * Math.sin(3 * t + rot)
    const x = rx * Math.cos(t) * wob
    const y = ry * Math.sin(t) * wob
    const r = toRad(rot)
    const dx = x * Math.cos(r) - y * Math.sin(r)
    const dy = x * Math.sin(r) + y * Math.cos(r)
    ring.push([+(lng + dx / (111.32 * Math.cos(toRad(lat)))).toFixed(5), +(lat + dy / 110.574).toFixed(5)])
  }
  ring[ring.length - 1] = ring[0]
  return { type: 'Polygon', coordinates: [ring] }
}

export function sarResult(code: string, scope: string[]): SarResult | null {
  const v = VOLCANOES.find((x) => x.code === code)
  if (!v || v.code !== MERAPI.code) return null
  const spots: [dLat: number, dLng: number, rx: number, ry: number, rot: number, arah: 'naik' | 'turun', db: number][] = [
    [-0.035, 0.012, 0.35, 1.3, 15, 'naik', 3.4],
    [-0.062, 0.018, 0.25, 0.9, 10, 'naik', 2.6],
    [-0.02, -0.008, 0.4, 0.6, 40, 'turun', -2.9],
    [-0.028, 0.045, 0.2, 0.7, 60, 'naik', 2.2],
    [-0.011, 0.002, 0.5, 0.45, 0, 'turun', -3.8],
  ]
  const features = spots.map(([dLat, dLng, rx, ry, rot, arah, db], i) => {
    const area = +(Math.PI * rx * ry).toFixed(4)
    return {
      type: 'Feature' as const,
      geometry: blob(v.lat + dLat, v.lng + dLng, rx, ry, rot),
      properties: {
        id: i + 1,
        luas_km2: area,
        arah,
        rerata_perubahan_db: db,
        titik_wakil: [+(v.lng + dLng).toFixed(5), +(v.lat + dLat).toFixed(5)] as [number, number],
      },
    }
  })
  const total = +features.reduce((n, f) => n + f.properties.luas_km2, 0).toFixed(4)
  const share: [string, number, number][] = [
    ['3404170', 0.52, 4.1],
    ['3310010', 0.21, 6.3],
    ['3404160', 0.12, 7.9],
    ['3309010', 0.07, 5.6],
  ]
  const ringkasan = share
    .filter(([id]) => scope.includes('*') || scope.some((s) => id.startsWith(s)))
    .map(([id, f, jarak]) => {
      const k = KECAMATAN.find((x) => x[0] === id)!
      return { id, nama: k[1].toUpperCase(), kabupaten: k[2].toUpperCase(), luas_berubah_km2: +(total * f).toFixed(4), jarak_titik_ke_perubahan_km: jarak }
    })
  return {
    id: 'sar_MER_20261208_20261212T2310',
    label: LABEL_SAR,
    sintetis: false,
    gunung: { kode: v.code, nama: v.name, lat: v.lat, lng: v.lng },
    tanggal_kejadian: '2026-12-08',
    dibuat_pada: hoursAgo(17),
    sumber_data: {
      arah_orbit: 'descending',
      orbit_relatif: 32,
      adegan_sebelum: [{ datetime: '2026-11-26T22:31:12Z' }, { datetime: '2026-12-02T22:31:10Z' }],
      adegan_sesudah: [{ datetime: '2026-12-08T22:31:09Z' }, { datetime: '2026-12-12T22:31:06Z' }],
      tahun_data: [2026],
    },
    total_luas_berubah_km2: total,
    perubahan: { type: 'FeatureCollection', features },
    ringkasan_kecamatan: ringkasan,
    luas_di_luar_kecamatan_terdaftar_km2: +(total * 0.08).toFixed(4),
    catatan: [
      'Perbandingan hamburan balik radar Sentinel-1 (log-ratio dB) antara komposit sebelum dan sesudah tanggal kejadian.',
      'Lereng curam menimbulkan layover/shadow radar; area itu bisa tidak terbaca atau terdistorsi.',
      'Perubahan vegetasi, kelembapan tanah, hujan, genangan, dan aktivitas manusia bisa menimbulkan alarm palsu.',
      'Ringkasan kecamatan memakai titik referensi kecamatan terdekat (Voronoi), bukan batas administrasi resmi.',
      'Estimasi ini tidak menyatakan atau memprediksi status/level gunung api; rujuk MAGMA Indonesia (PVMBG).',
    ],
  }
}

const OPS = ['bpbd', 'admin'] as const

export const sainsRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/sains/abu',
    handler: ({ query }) => {
      const hours = Math.min(12, Math.max(1, Number(query.get('hours') ?? 6) || 6))
      const data = abuResult(hours)
      return sainsOk(data, {
        source_updated_at: data.vona.issued_utc,
        label: LABEL_ABU,
        additional_sources: [{ ...OPEN_METEO, fetched_at: minutesAgo(12), used_for: 'angin per jam di lapisan tekanan' }],
      })
    },
  },
  {
    method: 'GET',
    path: '/api/public/sains/guncangan',
    handler: ({ query }) => {
      const amp = Math.min(2, Math.max(0, Number(query.get('amplifikasi_mmi') ?? 0) || 0))
      const keys = ['lat', 'lng', 'mag', 'depth'] as const
      const given = keys.filter((k) => query.get(k) !== null)
      if (given.length && given.length < 4)
        return fail(422, 'invalid', 'analisis what-if butuh lat, lng, mag, dan depth sekaligus')
      if (given.length === 4) {
        const [lat, lng, mag, depth] = keys.map((k) => Number(query.get(k)))
        if ([lat, lng, mag, depth].some((x) => !Number.isFinite(x)) || mag < 3 || mag > 9.5 || depth < 0 || depth > 700)
          return fail(422, 'invalid', 'parameter what-if di luar rentang (M 3–9,5; kedalaman 0–700 km)')
        const data = guncanganResult({ mag, depth, lat, lng, amp, lokasi: 'skenario what-if operator', waktu: null, id: null, mode: 'what_if' })
        return {
          status: 200,
          body: {
            data,
            attribution: {
              ...attribution(null),
              source: 'Skenario what-if pengguna (bukan laporan MAGMA)',
            },
            simulated: false,
          },
        }
      }
      const data = guncanganResult({
        mag: 5.2,
        depth: 24,
        lat: -8.42,
        lng: 110.31,
        amp,
        lokasi: '87 km BaratDaya GUNUNGKIDUL-DIY (contoh)',
        waktu: hoursAgo(3),
        id: 'contoh-gempa-01',
        mode: 'laporan_magma',
      })
      return sainsOk(data)
    },
  },
  {
    method: 'POST',
    path: '/api/ops/sains/rantai',
    auth: [...OPS],
    handler: ({ body }) => rantaiResult((body ?? {}) as Record<string, unknown>),
  },
  {
    method: 'GET',
    path: '/api/ops/sains/helicorder',
    auth: ['bpbd', 'admin', 'pengamat'],
    handler: ({ query }) => {
      const code = (query.get('volcano') ?? '').toUpperCase()
      if (!/^[A-Z]{2,8}$/.test(code)) return fail(422, 'invalid', 'Kode gunung api tidak sah')
      if (!VOLCANOES.some((v) => v.code === code))
        return fail(404, 'not_found', 'Helicorder untuk gunung api ini tidak ditemukan di MAGMA.')
      const menit = Number(query.get('menit_per_baris') ?? 30) || 30
      const data = heliResult(code.charCodeAt(0) * 31 + code.charCodeAt(1), menit)
      data.sumber = { volcano: code, scnl: `${code}_EHZ_VG_00`, url_gambar: null, waktu_sumber: minutesAgo(20) }
      return sainsOk(data)
    },
  },
  {
    method: 'POST',
    path: '/api/ops/sains/helicorder/analyze',
    auth: ['bpbd', 'admin', 'pengamat'],
    handler: ({ body }) => {
      const b = (body ?? {}) as { nama_berkas?: string; ukuran?: number; menit_per_baris?: number }
      if ((b.ukuran ?? 0) > 5 * 1024 * 1024) return fail(413, 'too_large', 'Gambar lebih dari 5 MB.')
      const name = (b.nama_berkas ?? 'helicorder.png').slice(0, 120)
      const seed = [...name].reduce((n, c) => n * 33 + c.charCodeAt(0), 7) + (b.ukuran ?? 0)
      const data = heliResult(seed, b.menit_per_baris ?? 30)
      data.sumber = { unggahan: true, nama_berkas: name, dianalisis_pada: new Date().toISOString() }
      return { status: 200, body: { data, attribution: null, simulated: false } }
    },
  },
  {
    method: 'GET',
    path: '/api/public/sains/lahar',
    handler: ({ query }) => {
      const code = (query.get('volcano') ?? 'MER').toUpperCase()
      if (!VOLCANOES.some((v) => v.code === code)) return fail(404, 'not_found', 'gunung tidak ditemukan')
      if (code !== MERAPI.code)
        return fail(503, 'lahar_unavailable', 'Data sungai OSM untuk gunung ini belum disiapkan di data contoh.')
      const hours = Math.min(48, Math.max(1, Number(query.get('hours') ?? 6) || 6))
      const base = attribution(null)
      return {
        status: 200,
        body: {
          data: laharResult(hours),
          attribution: {
            ...base,
            source: 'Estimasi Gethok Tular dari Open-Meteo (CC BY 4.0) dan OpenStreetMap (ODbL); koordinat gunung MAGMA Indonesia',
            disclaimer: `${LABEL_LAHAR}. ${base.disclaimer}`,
          },
          simulated: false,
        },
      }
    },
  },
  {
    method: 'GET',
    path: '/api/ops/sains/sar',
    auth: ['bpbd', 'admin', 'pengamat'],
    handler: ({ query, user }) => {
      const code = (query.get('volcano') ?? '').toUpperCase()
      if (!/^[A-Z]{3}$/.test(code)) return fail(422, 'invalid', 'Kode gunung harus 3 huruf (mis. MER)')
      const data = sarResult(code, user?.role === 'admin' ? ['*'] : (user?.region_scope ?? []))
      if (!data) return fail(404, 'not_found', `Belum ada hasil deteksi perubahan radar untuk gunung ${code}`)
      return {
        status: 200,
        body: {
          data,
          attribution: {
            ...attribution(data.sumber_data.adegan_sesudah?.at(-1)?.datetime ?? null),
            source: COPERNICUS.source,
            label: LABEL_SAR,
            copernicus: 'Contains modified Copernicus Sentinel data 2026',
            additional_sources: [
              { ...COPERNICUS, used_for: 'hamburan balik radar sebelum/sesudah kejadian' },
              { source: 'MAGMA Indonesia, PVMBG', used_for: 'kode dan lokasi gunung api' },
            ],
          },
          simulated: false,
        },
      }
    },
  },
]
