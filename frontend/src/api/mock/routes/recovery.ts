import type {
  DamageCategory,
  DamageReport,
  GladiCalibration,
  GladiResult,
  GladiSegment,
} from '../../types'
import roads from '../data/roads.json'
import { VILLAGES } from '../data/evacuation'
import { fail, ok } from '../http'
import type { MockRoute } from '../router'
import { getState, update } from '../store'

const LABEL = 'HASIL SIMULASI — perencanaan, bukan prediksi'
const DEFAULT_REACTION_S = 300
const SPEED = { foot: 1.2, car: 4.5 } // m/s, sama urutan besarnya dengan backend
const DETOUR = 1.35

const active = () => getState().simulation.enabled
const approved = () => active() && getState().operations.decision === 'disetujui'

function meters(a: { lat: number; lng: number }, b: { lat: number; lng: number }) {
  const dLat = (a.lat - b.lat) * 110_574
  const dLng = (a.lng - b.lng) * 111_320 * Math.cos((a.lat * Math.PI) / 180)
  return Math.hypot(dLat, dLng)
}

export function calibration(): GladiCalibration {
  const rows = getState().operations.checkins
  if (!active() || rows.length < 5)
    return {
      source: 'bawaan',
      n: rows.length,
      reaction_median_s: DEFAULT_REACTION_S,
      note: 'Asumsi perencanaan 5 menit; belum ada cukup data check-in untuk kalibrasi.',
    }
  return {
    source: 'data_checkin',
    n: rows.length,
    reaction_median_s: 684,
    note: 'Median waktu reaksi dihitung dari check-in Absen Evakuasi episode terakhir.',
  }
}

function slice(coords: number[][], from: number, to: number) {
  return { type: 'LineString' as const, coordinates: coords.slice(from, to + 1) }
}

/**
 * Gladi contoh: angka diturunkan dari jarak dusun ke pengungsian dan kapasitasnya, bukan model agen.
 * Di mode live, hasilnya dari model agen Mesa di atas graf jalan OSM (backend F22).
 */
export function runGladi(mode: 'foot' | 'car', reactionMin: number | null, seed: number): GladiResult {
  const calib = calibration()
  const reactionS = reactionMin != null ? reactionMin * 60 : calib.reaction_median_s
  const villages = VILLAGES.filter((v) => approved() || !v.is_new)
  const shelters = getState().operations.shelters.filter((s) => !s.in_zone)
  const arrivals: Record<string, number> = {}
  const times: { minutes: number; people: number }[] = []
  for (const v of villages) {
    const target = [...shelters].sort((a, b) => meters(v, a) - meters(v, b))[0]
    arrivals[target.id] = (arrivals[target.id] ?? 0) + v.people
    const travel = (meters(v, target) * DETOUR) / SPEED[mode]
    // Rombongan berangkat bertahap: sebagian tiba cepat, sisanya mengikuti waktu reaksi.
    for (const share of [0.3, 0.5, 0.2])
      times.push({
        minutes: (reactionS * (share === 0.2 ? 2.6 : share === 0.5 ? 1.2 : 0.6) + travel * (mode === 'car' ? 1.8 : 1.1)) / 60,
        people: Math.round(v.people * share),
      })
  }
  times.sort((a, b) => a.minutes - b.minutes)
  const people = times.reduce((n, t) => n + t.people, 0)
  const at = (p: number) => {
    let sum = 0
    for (const t of times) {
      sum += t.people
      if (sum >= people * p) return Math.round(t.minutes)
    }
    return null
  }
  const route = roads.wukirsari_foot[0].geometry.coordinates
  const load = Math.min(180, Math.round((people / (mode === 'car' ? 900 : 1600)) * 100))
  const busiest: GladiSegment[] = [
    { name: 'Ruas selatan Kepuharjo', highway: 'tertiary', length_m: 860, peak_people: Math.round(people * 0.42), peak_load_pct: load, geometry: slice(route, 6, 9) },
    { name: 'Ruas menuju Cangkringan', highway: 'secondary', length_m: 1240, peak_people: Math.round(people * 0.31), peak_load_pct: Math.round(load * 0.74), geometry: slice(route, 12, 16) },
    { name: 'Ruas utara Kalitengah', highway: 'unclassified', length_m: 520, peak_people: Math.round(people * 0.18), peak_load_pct: Math.round(load * 0.52), geometry: slice(route, 1, 4) },
  ]
  const result = shelters
    .filter((s) => arrivals[s.id])
    .map((s) => {
      const after = s.occupied + arrivals[s.id]
      return {
        shelter_id: s.id,
        name: s.name,
        capacity: s.capacity,
        occupied_now: s.occupied,
        arrivals: arrivals[s.id],
        total_after: after,
        over_capacity: after > s.capacity,
        excess: Math.max(0, after - s.capacity),
      }
    })
    .sort((a, b) => Number(b.over_capacity) - Number(a.over_capacity) || b.excess - a.excess)
  return {
    label: LABEL,
    simulated: active(),
    volcano_code: 'MER',
    mode,
    created_at: new Date().toISOString(),
    zones: [{ id: approved() ? 'zone-7' : 'zone-5', label: approved() ? 'Zona kerja 7 km' : 'Zona Rekomendasi 5 km' }],
    households: villages.reduce((n, v) => n + v.households, 0),
    people,
    unreachable_people: 0,
    not_arrived_people: 0,
    evacuation_minutes: { p50: at(0.5), p90: at(0.9), p100: at(1) },
    busiest_segments: busiest,
    shelters: result,
    over_capacity: result.filter((s) => s.over_capacity),
    parameters: { reaction_median_s: reactionS, seed },
    calibration: calib,
    attribution: 'Jalan: © OpenStreetMap contributors (ODbL). Zona: MAGMA Indonesia, PVMBG.',
  }
}

/** Skor contoh yang stabil per foto; di server, saran datang dari OpenCLIP. */
function demoSuggestion(photo: string): Record<DamageCategory, number> {
  let h = 0
  for (let i = 0; i < photo.length; i += 97) h = (h * 31 + photo.charCodeAt(i)) >>> 0
  const a = 0.15 + (h % 50) / 100
  const b = 0.1 + ((h >>> 8) % 40) / 100
  const c = Math.max(0.05, 1 - a - b)
  const t = a + b + c
  return { ringan: +(b / t).toFixed(3), sedang: +(a / t).toFixed(3), berat: +(c / t).toFixed(3) }
}

export const recoveryRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/ops/gladi/calibration',
    auth: ['admin', 'bpbd'],
    handler: () => ok(calibration(), { simulated: active(), disaster: false }),
  },
  {
    method: 'POST',
    path: '/api/ops/gladi',
    auth: ['admin', 'bpbd'],
    handler: ({ body }) => {
      const b = (body ?? {}) as { mode?: string; reaction_median_min?: number | null; seed?: number }
      const mode = b.mode === 'car' ? 'car' : 'foot'
      const reaction = b.reaction_median_min ?? null
      if (reaction != null && (reaction < 0 || reaction > 240))
        return fail(422, 'gladi_invalid', 'Waktu reaksi harus 0–240 menit.')
      return ok(runGladi(mode, reaction, b.seed ?? 7), { simulated: active() })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/damage',
    auth: ['admin', 'bpbd', 'desa', 'posko'],
    handler: ({ query }) => {
      const status = query.get('status')
      const rows = getState()
        .operations.damage.filter((r) => r.simulated === active())
        .filter((r) => !status || r.status === status)
      return ok<DamageReport[]>(rows, { simulated: active(), disaster: false })
    },
  },
  {
    method: 'POST',
    path: '/api/ops/damage',
    auth: ['admin', 'bpbd', 'desa', 'posko'],
    handler: ({ body }) => {
      const b = (body ?? {}) as Record<string, unknown>
      const photo = typeof b.photo === 'string' ? b.photo : ''
      const lat = Number(b.lat)
      const lng = Number(b.lng)
      if (!photo.startsWith('data:image/'))
        return fail(422, 'damage_photo', 'Foto wajib berupa gambar JPEG atau PNG.')
      if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < -11 || lat > 6 || lng < 95 || lng > 141)
        return fail(422, 'damage_location', 'Lokasi di luar wilayah Indonesia.')
      const scores = demoSuggestion(photo)
      const top = (Object.keys(scores) as DamageCategory[]).sort((x, y) => scores[y] - scores[x])[0]
      const report: DamageReport = {
        id: `dmg-${Date.now().toString(36)}`,
        lat: +lat.toFixed(6),
        lng: +lng.toFixed(6),
        region_id: String(b.region_id ?? '3404170'),
        suggested_category: top,
        suggestion: scores,
        suggestion_label: 'draf, diverifikasi petugas',
        verified_category: null,
        verified_at: null,
        status: 'draf',
        note: typeof b.note === 'string' && b.note ? b.note.slice(0, 500) : null,
        created_at: new Date().toISOString(),
        photo_url: photo,
        simulated: active(),
      }
      update((s) => ({ ...s, operations: { ...s.operations, damage: [report, ...s.operations.damage].slice(0, 12) } }))
      return { ...ok(report, { simulated: active(), disaster: false }), status: 201 }
    },
  },
  {
    method: 'POST',
    path: '/api/ops/damage/:id/verify',
    auth: ['admin', 'bpbd', 'desa'],
    handler: ({ params, body }) => {
      const b = (body ?? {}) as { category?: string; confirm?: boolean }
      if (b.confirm !== true) return fail(422, 'confirm_required', 'Konfirmasi diperlukan.')
      if (!['ringan', 'sedang', 'berat'].includes(b.category ?? ''))
        return fail(422, 'invalid', 'Kategori tidak dikenal.')
      const found = getState().operations.damage.find((r) => r.id === params.id)
      if (!found) return fail(404, 'not_found', 'Laporan kerusakan tidak ditemukan.')
      const next: DamageReport = {
        ...found,
        verified_category: b.category as DamageCategory,
        verified_at: new Date().toISOString(),
        status: 'terverifikasi',
      }
      update((s) => ({
        ...s,
        operations: { ...s.operations, damage: s.operations.damage.map((r) => (r.id === found.id ? next : r)) },
      }))
      return ok(next, { simulated: active(), disaster: false })
    },
  },
]
