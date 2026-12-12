import type { Health, VolcanoDetail } from '../../types'
import { MERAPI, VOLCANOES, recommendationFor } from '../data/volcanoes'
import { fail, hoursAgo, ok, plain } from '../http'
import type { MockRoute } from '../router'
import { getState } from '../store'

function detail(code: string): VolcanoDetail | null {
  const v = VOLCANOES.find((x) => x.code === code)
  if (!v) return null
  const rec = recommendationFor(v.code, v.name, v.level)
  const issued = hoursAgo(v.code === MERAPI.code ? 5 : 11)
  return {
    ...v,
    var_latest: {
      noticenumber: `${v.code}-${issued.slice(0, 10).replaceAll('-', '')}-1200`,
      issued_at: issued,
      period: 'Periode pengamatan 00.00–06.00 WIB',
      visual: rec.visual,
      seismic: rec.seismic,
      recommendation: rec.text,
      url: 'https://magma.esdm.go.id',
    },
    ven_latest:
      v.code === 'SMR'
        ? {
            id: 'ven-smr-contoh',
            issued_at: hoursAgo(3),
            text: 'Terjadi erupsi G. Semeru dengan tinggi kolom abu teramati ±800 m di atas puncak, berwarna kelabu dengan intensitas sedang hingga tebal ke arah barat daya.',
            url: 'https://magma.esdm.go.id',
          }
        : null,
    vona_latest:
      v.level >= 2
        ? {
            uuid: `vona-${v.code.toLowerCase()}-contoh`,
            issued_at: hoursAgo(v.code === 'SMR' ? 3 : 20),
            color_code: v.level >= 3 ? 'ORANGE' : 'YELLOW',
            ash_direction: v.code === 'SMR' ? 'barat daya' : null,
            text: `Volcanic activity at ${v.name}. Ash cloud ${v.code === 'SMR' ? 'moving to southwest' : 'not observed'}.`,
            url: 'https://magma.esdm.go.id',
          }
        : null,
    official_zone:
      rec.radius_km > 0
        ? {
            NAMOBJ: v.name.toUpperCase(),
            REKOM: rec.text,
            RADUM: rec.radius_km * 1000,
            TIM: '2024-01-16Z',
            THNREK: 2024,
            STSAPI: v.level,
          }
        : null,
    zone_mismatch: null,
    magma_url: 'https://magma.esdm.go.id',
  }
}

export const publicRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/health',
    handler: () => {
      const s = getState()
      const body: Health = {
        status: s.staleTest ? 'stale' : 'ok',
        simulation: s.simulation.enabled,
        server_time: new Date().toISOString(),
      }
      return plain(body)
    },
  },
  {
    method: 'GET',
    path: '/api/public/volcanoes',
    handler: () => ok(VOLCANOES, { sourceUpdatedAt: hoursAgo(1) }),
  },
  {
    method: 'GET',
    path: '/api/public/volcanoes/:code',
    handler: ({ params }) => {
      const d = detail(params.code)
      return d ? ok(d, { sourceUpdatedAt: d.var_latest?.issued_at ?? null }) : fail(404, 'not_found', 'Gunung tidak ditemukan.')
    },
  },
]
