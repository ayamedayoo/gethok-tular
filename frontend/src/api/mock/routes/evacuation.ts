import type { DusunProgress, EvacProgress } from '../../types'
import { circle } from '../geo'
import { fail, ok, plain } from '../http'
import type { MockRoute } from '../router'
import { VOLCANOES } from '../volcanoes'

const merapi = VOLCANOES.find((volcano) => volcano.code === 'MER')!
const started = '2026-12-13T02:12:00Z'
const sourceIssued = '2026-12-13T02:00:00Z'

// Koordinat dan angka penempatan untuk skenario UI, tanpa data warga.
const rows = [
  ['Petung', 53, 173, 5, 10, true, -7.590, 110.468],
  ['Pangukrejo', 49, 161, 11, 9, true, -7.598, 110.435],
  ['Kinahrejo', 55, 184, 21, 8, true, -7.591, 110.423],
  ['Srunen', 78, 266, 55, 6, false, -7.574, 110.458],
  ['Kalitengah Kidul', 95, 313, 80, 4, false, -7.577, 110.438],
  ['Kalitengah Lor', 90, 291, 90, 0, false, -7.570, 110.441],
] as const

const dusun: DusunProgress[] = rows.map(([name, households, people, safe, vulnerable_waiting, is_new, lat, lng]) => ({
  name, households, people, safe, vulnerable_waiting, is_new, lat, lng,
  desa: 'Glagaharjo',
  self_evacuated: 0,
  must_move: 0,
  done_at: safe === households ? '2026-12-13T03:58:00Z' : null,
}))

const demo: EvacProgress = {
  episode: {
    id: 'latihan-merapi',
    volcano_code: merapi.code,
    volcano_name: merapi.name,
    previous_zone_label: '5 km',
    zone_label: '7 km',
    source_issued_at: sourceIssued,
    started_at: started,
    simulated: true,
    recommendation_text: 'Latihan evakuasi untuk perluasan radius 5 km menjadi 7 km.',
  },
  zones: { previous: circle(merapi.lat, merapi.lng, 5), current: circle(merapi.lat, merapi.lng, 7) },
  totals: {
    dusun: dusun.length,
    households: dusun.reduce((total, area) => total + area.households, 0),
    people: dusun.reduce((total, area) => total + area.people, 0),
    safe_households: dusun.reduce((total, area) => total + area.safe, 0),
    new_households: dusun.filter((area) => area.is_new).reduce((total, area) => total + area.households, 0),
    vulnerable: 37,
    vulnerable_picked: 0,
  },
  dusun,
  shelters_in_zone: [{ id: 'glagaharjo-demo', name: 'Barak Glagaharjo', occupants: 18, emptied_at: null }],
  timeline: [
    { at: started, percent: 0 },
    { at: '2026-12-13T03:41:00Z', percent: 50 },
    { at: '2026-12-13T04:05:00Z', percent: 62 },
  ],
}

export const evacuationRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/ops/evac-progress',
    auth: ['admin', 'bpbd', 'desa'],
    handler: () => ok(demo, { sourceUpdatedAt: sourceIssued }),
  },
  {
    method: 'GET',
    path: '/api/ops/evac-progress/:episode_id/report.md',
    auth: ['admin', 'bpbd'],
    handler: ({ params }) => params.episode_id === demo.episode.id
      ? plain([
          '# Laporan Pelaksanaan Evakuasi Merapi',
          'SIMULASI — DATA LATIHAN',
          demo.episode.recommendation_text,
          `${demo.totals.safe_households} dari ${demo.totals.households} KK tercatat aman.`,
          ...dusun.map((area) => `- ${area.name}: ${area.safe} dari ${area.households} KK aman`),
        ].join('\n\n'))
      : fail(404, 'not_found', 'Episode tidak ditemukan.'),
  },
]
