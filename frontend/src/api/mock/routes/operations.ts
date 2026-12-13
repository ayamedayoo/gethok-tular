import type { Polygon } from 'geojson'
import type { EvacProgress, HazardZone, HouseholdRow } from '../../types'
import {
  initialOperations,
  VILLAGES,
  SHELTERS,
  DEMO_TIME,
  RECOMMENDATION,
} from '../data/evacuation'
import { MERAPI } from '../data/volcanoes'
import { circle, insideRing } from '../geo'
import { fail, ok, plain } from '../http'
import type { MockRoute } from '../router'
import { getState, update } from '../store'

const active = () => getState().simulation.enabled
const approved = () =>
  active() && getState().operations.decision === 'disetujui'
const roles = ['admin', 'bpbd', 'desa'] as const
const bodyOf = (body: unknown) => (body ?? {}) as Record<string, unknown>
const isSafe = (h: HouseholdRow) =>
  h.status === 'aman' || h.status === 'mandiri'
function visibleHouseholds() {
  const rows = getState().operations.households
  return approved()
    ? rows
    : rows.filter((h) => !VILLAGES.find((v) => v.name === h.dusun)?.is_new)
}
export function progress(): EvacProgress {
  const rows = visibleHouseholds()
  const villages = VILLAGES.filter((v) => approved() || !v.is_new).map((v) => {
    const homes = rows.filter((h) => h.dusun === v.name)
    return {
      ...v,
      safe: homes.filter((h) => h.status === 'aman').length,
      self_evacuated: homes.filter((h) => h.status === 'mandiri').length,
      must_move: homes.filter((h) => h.status === 'perlu_pindah').length,
      vulnerable_waiting: homes
        .filter((h) => !isSafe(h))
        .reduce(
          (n, h) => n + h.vulnerable.filter((v) => !v.picked_up_at).length,
          0,
        ),
      done_at: homes.every(isSafe)
        ? (v.done_at ?? new Date().toISOString())
        : null,
    }
  })
  return {
    episode: {
      id: approved() ? 'merapi-7km' : 'merapi-5km',
      volcano_code: 'MER',
      volcano_name: 'Merapi',
      zone_label: approved() ? '7 km' : '5 km',
      previous_zone_label: approved() ? '5 km' : null,
      recommendation_text: RECOMMENDATION,
      source_issued_at: DEMO_TIME,
      started_at: DEMO_TIME,
      simulated: active(),
    },
    totals: {
      dusun: villages.length,
      households: rows.length,
      people: rows.reduce((n, h) => n + h.members, 0),
      safe_households: rows.filter(isSafe).length,
      new_households: approved() ? 160 : 0,
      vulnerable: 37,
      vulnerable_picked:
        37 - villages.reduce((n, v) => n + v.vulnerable_waiting, 0),
    },
    dusun: villages,
    shelters_in_zone: approved()
      ? getState()
          .operations.shelters.filter((s) => s.in_zone)
          .map((s) => ({
            id: s.id,
            name: s.name,
            occupants: s.occupied,
            emptied_at: s.occupied === 0 ? new Date().toISOString() : null,
          }))
      : [],
    timeline: getState().operations.timeline,
  }
}
function recordProgress() {
  const p = progress()
  const percent = Math.round(
    (100 * p.totals.safe_households) / p.totals.households,
  )
  update((s) => ({
    ...s,
    operations: {
      ...s.operations,
      timeline: [
        ...s.operations.timeline,
        { at: new Date().toISOString(), percent },
      ],
    },
  }))
}
function zones(): HazardZone[] {
  const base: HazardZone = {
    id: 'zone-5',
    volcano_code: 'MER',
    kind: 'official_rek',
    status: 'disetujui',
    label: 'Zona contoh 5 km per 25 April 2023',
    official_props: null,
    source_sentence: null,
    source_issued_at: DEMO_TIME,
    radius_km: 5,
    geometry: circle(MERAPI.lat, MERAPI.lng, 5),
    created_at: DEMO_TIME,
    approved_at: DEMO_TIME,
    simulated: active(),
  }
  const drawn = manualZones().filter((z) => !z.simulated || active())
  return active()
    ? [
        base,
        {
          ...base,
          id: 'zone-7',
          kind: 'radius',
          status: getState().operations.decision,
          radius_km: 7,
          geometry: circle(MERAPI.lat, MERAPI.lng, 7),
          label:
            'Zona kerja operator, turunan dari rekomendasi VAR 12/12/2026 09.12 WIB, bukan peta resmi',
          source_sentence: RECOMMENDATION,
        },
        ...drawn,
      ]
    : [base, ...drawn]
}
// State lama di localStorage belum punya daftar ini.
const manualZones = () => getState().operations.manualZones ?? []
/** Aturan sama dengan backend `zones.create_manual`: poligon tertutup, di Indonesia, sisi terpanjang ±1°. */
function manualPolygon(geometry: unknown): Polygon | string {
  const g = geometry as Polygon | undefined
  const ring = g?.type === 'Polygon' ? g.coordinates?.[0] : undefined
  if (!Array.isArray(ring) || ring.length < 4) return 'gambar minimal tiga titik sudut'
  const [first, last] = [ring[0], ring[ring.length - 1]]
  if (first[0] !== last[0] || first[1] !== last[1]) return 'cincin poligon harus tertutup'
  const xs = ring.map((c) => c[0])
  const ys = ring.map((c) => c[1])
  if (Math.min(...xs) < 95 || Math.max(...xs) > 141 || Math.min(...ys) < -11 || Math.max(...ys) > 6)
    return 'geometri di luar wilayah Indonesia'
  if (Math.max(...xs) - Math.min(...xs) > 1 || Math.max(...ys) - Math.min(...ys) > 1)
    return 'zona manual terlalu luas (maks. ±100 km)'
  return g as Polygon
}
/** Dusun dan pengungsian contoh yang masuk zona gambar tetapi belum masuk zona resmi 5 km. */
function manualImpact(zone: HazardZone) {
  const ring = (zone.geometry as Polygon).coordinates[0]
  const official = circle(MERAPI.lat, MERAPI.lng, 5).coordinates[0]
  const added = (lat: number, lng: number) =>
    insideRing([lng, lat], ring) && !insideRing([lng, lat], official)
  const dusun = VILLAGES.filter((v) => added(v.lat, v.lng))
  return {
    new_dusun: dusun.length,
    new_households: dusun.reduce((n, v) => n + v.households, 0),
    shelters: SHELTERS.filter((s) => added(s.lat, s.lng)).map(({ id, name }) => ({ id, name })),
  }
}
export const operationsRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/sim/state',
    handler: () =>
      ok(getState().simulation, { simulated: active(), disaster: false }),
  },
  {
    method: 'GET',
    path: '/api/ops/simulation',
    auth: ['admin'],
    handler: () => ok(getState().simulation),
  },
  {
    method: 'POST',
    path: '/api/ops/simulation',
    auth: ['admin'],
    handler: ({ body }) => {
      const b = bodyOf(body)
      if (b.confirm !== true)
        return fail(422, 'confirmation', 'Konfirmasi diperlukan.')
      if (b.enabled && b.scenario !== 'merapi_5_7')
        return fail(422, 'scenario', 'Skenario belum tersedia.')
      update((s) => ({
        ...s,
        simulation: {
          enabled: Boolean(b.enabled),
          scenario: b.enabled ? 'merapi_5_7' : null,
          started_at: b.enabled ? new Date().toISOString() : null,
        },
        operations: initialOperations(),
      }))
      return ok(getState().simulation, { simulated: active() })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/zones',
    auth: [...roles],
    handler: () => ok(zones(), { simulated: active() }),
  },
  {
    method: 'POST',
    path: '/api/ops/zones',
    auth: [...roles],
    handler: ({ body }) => {
      const b = bodyOf(body)
      const code = String(b.volcano_code ?? '')
      if (!/^[A-Za-z]{1,5}$/.test(code)) return fail(422, 'zone', 'zona tidak sah: kode gunung tidak sah')
      const geometry = manualPolygon(b.geometry)
      if (typeof geometry === 'string') return fail(422, 'zone', `zona tidak sah: ${geometry}`)
      const now = new Date().toISOString()
      const zone: HazardZone = {
        id: `zone-m-${Date.now()}`,
        volcano_code: code.toUpperCase(),
        kind: 'manual',
        status: 'draf',
        label: 'Zona kerja operator (digambar manual), bukan peta resmi',
        official_props: null,
        source_sentence: null,
        source_issued_at: null,
        radius_km: null,
        geometry,
        created_at: now,
        approved_at: null,
        simulated: active(),
      }
      update((s) => ({ ...s, operations: { ...s.operations, manualZones: [...manualZones(), zone] } }))
      return { ...ok(zone, { simulated: active() }), status: 201 }
    },
  },
  {
    method: 'GET',
    path: '/api/ops/zones/:id/impact',
    auth: [...roles],
    handler: ({ params }) => {
      const drawn = zones().find((z) => z.id === params.id && z.kind === 'manual')
      if (drawn) return ok(manualImpact(drawn), { simulated: drawn.simulated })
      return active() && params.id === 'zone-7'
        ? ok({ new_dusun: 3, new_households: 160, shelters: [{ id: 'glagaharjo', name: 'Barak Glagaharjo' }] },
          { simulated: true })
        : fail(404, 'zone', 'Draf zona tidak ditemukan.')
    },
  },
  ...(['approve', 'reject'] as const).map((action) => ({
    method: 'POST' as const,
    path: `/api/ops/zones/:id/${action}`,
    auth: ['admin', 'bpbd'] as ('admin' | 'bpbd')[],
    handler: ({
      body,
      params,
    }: {
      body: unknown
      params: Record<string, string>
    }) => {
      const drawn = zones().find((z) => z.id === params.id && z.kind === 'manual')
      if (drawn) {
        if (bodyOf(body).confirm !== true)
          return fail(422, 'confirmation', 'Konfirmasi diperlukan.')
        if (drawn.status !== 'draf') return fail(409, 'decision', 'Zona sudah diputuskan.')
        const decided: HazardZone = {
          ...drawn,
          status: action === 'approve' ? 'disetujui' : 'ditolak',
          approved_at: new Date().toISOString(),
        }
        update((s) => ({
          ...s,
          operations: {
            ...s.operations,
            manualZones: manualZones().map((z) => (z.id === drawn.id ? decided : z)),
          },
        }))
        return ok(decided, { simulated: decided.simulated })
      }
      if (!active() || params.id !== 'zone-7')
        return fail(404, 'zone', 'Draf zona tidak ditemukan.')
      if (bodyOf(body).confirm !== true)
        return fail(422, 'confirmation', 'Konfirmasi diperlukan.')
      if (getState().operations.decision !== 'draf')
        return fail(
          409,
          'decision',
          'Zona sudah diputuskan. Mulai ulang latihan untuk draf baru.',
        )
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          decision: action === 'approve' ? 'disetujui' : 'ditolak',
        },
      }))
      return ok(zones()[1], { simulated: true })
    },
  })),
  {
    method: 'GET',
    path: '/api/public/zones',
    handler: () =>
      ok(
        zones().filter((z) => z.status === 'disetujui'),
        { simulated: active() },
      ),
  },
  {
    method: 'GET',
    path: '/api/ops/evac-progress',
    auth: [...roles],
    handler: () => ok(active() ? progress() : null, { simulated: active() }),
  },
  {
    method: 'GET',
    path: '/api/ops/evac-progress/:id/households',
    auth: [...roles],
    handler: ({ query, params }) => {
      if (!active() || params.id !== progress().episode.id)
        return fail(404, 'episode', 'Episode tidak aktif.')
      let rows = visibleHouseholds()
      if (query.get('dusun'))
        rows = rows.filter((h) => h.dusun === query.get('dusun'))
      if (query.get('status') === 'belum') rows = rows.filter((h) => !isSafe(h))
      return ok(rows, { simulated: true })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/evac-progress/:id/report.md',
    auth: ['admin', 'bpbd'],
    handler: ({ params }) => {
      const data = progress()
      if (!active() || params.id !== data.episode.id) return fail(404, 'episode', 'Episode tidak ditemukan.')
      return plain(['# Laporan Pelaksanaan Rekomendasi', 'SIMULASI — BUKAN DATA RESMI',
        'Sumber: MAGMA Indonesia, PVMBG', data.episode.recommendation_text,
        'Angka ini dihitung Gethok Tular dari data check-in dan laporan petugas, bukan data resmi PVMBG.',
        `${data.totals.safe_households}/${data.totals.households} KK aman`,
        ...data.dusun.map((d) => `- ${d.name}: ${d.safe + d.self_evacuated}/${d.households} KK aman`),
      ].join('\n\n'))
    },
  },
  {
    method: 'POST',
    path: '/api/ops/households/:id/self-evacuated',
    auth: [...roles],
    handler: ({ params, body }) => {
      if (!active())
        return fail(409, 'simulation', 'Aktifkan latihan terlebih dahulu.')
      const home = visibleHouseholds().find((h) => h.id === params.id)
      if (!home) return fail(404, 'household', 'Keluarga tidak ditemukan.')
      if (bodyOf(body).confirm !== true)
        return fail(422, 'confirmation', 'Pastikan tujuan berada di luar zona.')
      if (isSafe(home)) return ok(home, { simulated: true })
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          households: s.operations.households.map((h) =>
            h.id === home.id
              ? { ...h, status: 'mandiri', shelter_name: 'Mengungsi mandiri' }
              : h,
          ),
        },
      }))
      recordProgress()
      return ok(true, { simulated: true })
    },
  },
  {
    method: 'GET',
    path: '/api/public/shelters',
    handler: () =>
      ok(
        getState().operations.shelters.map((s) => ({
          ...s,
          in_zone: approved() && s.in_zone,
        })),
        { disaster: false, simulated: active() },
      ),
  },
  {
    method: 'GET',
    path: '/api/ops/checkins',
    auth: ['admin', 'bpbd', 'posko'],
    handler: () =>
      ok(active() ? getState().operations.checkins : [], {
        disaster: false,
        simulated: active(),
      }),
  },
  {
    method: 'POST',
    path: '/api/ops/checkins',
    auth: ['admin', 'bpbd', 'posko'],
    handler: ({ body }) => {
      if (!active())
        return fail(
          409,
          'simulation',
          'Aktifkan latihan sebelum mencatat check-in contoh.',
        )
      const b = bodyOf(body)
      const ops = getState().operations
      if (
        b.scenario_started_at &&
        b.scenario_started_at !== getState().simulation.started_at
      )
        return fail(
          409,
          'scenario',
          'Antrean berasal dari latihan sebelumnya. Periksa dan hapus antrean lama.',
        )
      const existing = ops.checkins.find((c) => c.request_id === b.request_id)
      if (existing) return ok(existing, { simulated: true, disaster: false })
      const home = ops.households.find((h) => h.code === b.household_code)
      const shelter = ops.shelters.find((s) => s.id === b.shelter_id)
      if (!shelter || (b.household_code && !home))
        return fail(
          422,
          'input',
          'Kode keluarga atau pengungsian tidak ditemukan.',
        )
      const members = home?.members ?? Number(b.people)
      if (!home && (typeof b.head_name !== 'string' || !b.head_name.trim() || b.head_name.length > 120 || !Number.isInteger(members) || members < 1 || members > 30))
        return fail(422, 'input', 'Isi nama kepala keluarga dan jumlah anggota (1–30).')
      if (home && (
        ops.checkins.some(
          (c) => c.household_code === home.code && !c.checked_out_at,
        )
      ))
        return fail(409, 'duplicate', 'Keluarga sudah tercatat masuk.')
      if (shelter.in_zone && approved())
        return fail(422, 'zone', 'Pengungsian berada dalam zona aktif.')
      if (shelter.occupied + members > shelter.capacity)
        return fail(409, 'full', 'Kapasitas pengungsian tidak cukup.')
      if (home && isSafe(home))
        return fail(
          409,
          'duplicate',
          'Keluarga sudah tercatat aman. Catat check-out sebelum kedatangan baru.',
        )
      const composition = bodyOf(b.composition)
      if (
        Object.values(composition).some(
          (x) => !Number.isInteger(x) || Number(x) < 0,
        ) ||
        Object.values(composition).reduce<number>((n, x) => n + Number(x), 0) >
          members
      )
        return fail(
          422,
          'composition',
          'Jumlah kebutuhan khusus melebihi anggota keluarga.',
        )
      const checkin = {
        id: crypto.randomUUID(),
        request_id: String(b.request_id),
        household_code: home?.code ?? null,
        head_name: home?.head_name ?? String(b.head_name).trim(),
        shelter_id: shelter.id,
        people: members,
        composition: {
          balita: Number(composition.balita ?? 0),
          lansia: Number(composition.lansia ?? 0),
          disabilitas: Number(composition.disabilitas ?? 0),
          ibu_hamil: Number(composition.ibu_hamil ?? 0),
        },
        checked_in_at: new Date().toISOString(),
        checked_out_at: null,
        searchable: Boolean(b.searchable),
      }
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          checkins: [checkin, ...s.operations.checkins],
          shelters: s.operations.shelters.map((x) => {
            if (x.id === shelter.id)
              return { ...x, occupied: x.occupied + members }
            if (home?.status === 'perlu_pindah' && x.name === home.shelter_name)
              return { ...x, occupied: Math.max(0, x.occupied - home.members) }
            return x
          }),
          households: s.operations.households.map((h) =>
            h.id === home?.id
              ? { ...h, status: 'aman', shelter_name: shelter.name }
              : h,
          ),
        },
      }))
      recordProgress()
      return ok(checkin, { simulated: true, disaster: false })
    },
  },
  {
    method: 'POST',
    path: '/api/ops/checkins/:id/checkout',
    auth: ['admin', 'bpbd', 'posko'],
    handler: ({ params }) => {
      const c = getState().operations.checkins.find((x) => x.id === params.id)
      if (!c || !active())
        return fail(404, 'checkin', 'Check-in tidak ditemukan.')
      if (!c.checked_out_at) {
        update((s) => ({
          ...s,
          operations: {
            ...s.operations,
            checkins: s.operations.checkins.map((x) =>
              x.id === c.id
                ? { ...x, checked_out_at: new Date().toISOString() }
                : x,
            ),
            shelters: s.operations.shelters.map((x) =>
              x.id === c.shelter_id
                ? { ...x, occupied: Math.max(0, x.occupied - c.people) }
                : x,
            ),
            households: s.operations.households.map((h) =>
              h.code === c.household_code
                ? { ...h, status: 'belum', shelter_name: null }
                : h,
            ),
          },
        }))
        recordProgress()
      }
      return ok(true, { simulated: true, disaster: false })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/dashboard/summary',
    auth: [...roles],
    handler: () => {
      const p = progress()
      return ok(
        {
          volcanoes_elevated: 11,
          alerts_24h: 4,
          evacuees: getState().operations.shelters.reduce(
            (n, s) => n + s.occupied,
            0,
          ),
          vulnerable_waiting: p.totals.vulnerable - p.totals.vulnerable_picked,
          mesh_nodes_online: 2,
          mesh_nodes_total: 3,
          system: getState().staleTest ? 'stale' : 'ok',
          quota: { used: 2104, limit: 5000 },
        },
        { simulated: active() },
      )
    },
  },
  {
    method: 'POST',
    path: '/api/ops/announce',
    auth: [...roles],
    handler: ({ body }) => {
      if (!active() || bodyOf(body).confirm !== true)
        return fail(
          422,
          'confirmation',
          'Aktifkan latihan dan konfirmasi pengumuman.',
        )
      const item = {
        id: crypto.randomUUID(),
        text: '[SIMULASI] GT|A1F3|MERAPI L3|Radius 7km dr puncak|12/12 09:12|MAGMA-PVMBG bukan kanal resmi',
        sent_at: new Date().toISOString(),
      }
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          deliveries: [...s.operations.deliveries, item],
        },
      }))
      return ok(item, { simulated: true })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/announce/preview',
    auth: [...roles],
    handler: () => active()
      ? ok({ text: '[SIMULASI] GT|A1F3|MERAPI L3|Radius 7km dr puncak|MAGMA-PVMBG bukan kanal resmi',
          regions: ['3404070'] }, { simulated: true })
      : fail(422, 'simulation', 'Aktifkan latihan untuk mencoba jaringan contoh.'),
  },
  {
    method: 'GET',
    path: '/api/ops/announcement-script',
    auth: [...roles],
    handler: () => ok({ text: '[SIMULASI]\nSumber: MAGMA Indonesia, PVMBG.\n' + RECOMMENDATION +
      '\nIkuti arahan petugas. Gethok Tular bukan kanal peringatan resmi PVMBG.' }, { simulated: active() }),
  },
]

// Satu kedatangan contoh setiap 45 detik, hanya selama episode latihan disetujui.
export function advanceScenario() {
  const state = getState()
  if (!approved() || Date.now() - state.operations.last_advance < 45000) return
  update((s) => ({
    ...s,
    operations: { ...s.operations, last_advance: Date.now() },
  }))
  const home = visibleHouseholds().find((h) => h.status === 'belum')
  const shelter = state.operations.shelters.find(
    (s) => !s.in_zone && s.occupied + (home?.members ?? 0) <= s.capacity,
  )
  if (!home || !shelter) return
  const route = operationsRoutes.find(
    (r) => r.path === '/api/ops/checkins' && r.method === 'POST',
  )
  route?.handler({
    params: {},
    query: new URLSearchParams(),
    user: null,
    body: {
      request_id: 'scenario-' + home.id,
      household_code: home?.code ?? null,
      shelter_id: shelter.id,
      composition: {},
    },
  })
}
