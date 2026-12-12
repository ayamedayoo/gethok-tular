import type { Health, VolcanoDetail } from '../../types'
import { MERAPI, VOLCANOES, recommendationFor } from '../data/volcanoes'
import { DEMO_TIME, RECOMMENDATION } from '../data/evacuation'
import { circle } from '../geo'
import { fail, hoursAgo, ok, plain } from '../http'
import type { MockRoute } from '../router'
import { getState } from '../store'

const ZONE_KM: Record<string, number> = { LWK: 5 }
const ZONE_TIM: Record<string, string> = {
  MER: '2023-04-25Z',
  LWK: '2024-01-16Z',
  SMR: '2023-12-04Z',
}
const ZONE_TEXT: Record<string, string> = {
  LWK: 'Masyarakat di sekitar G. Lewotobi Laki-laki dan pengunjung/wisatawan tidak melakukan aktivitas apa pun dalam radius 5 km dari pusat erupsi G. Lewotobi Laki-laki.',
}

function detail(code: string): VolcanoDetail | null {
  const v = VOLCANOES.find((x) => x.code === code)
  if (!v) return null
  const baseline = recommendationFor(v.code, v.name, v.level)
  const scenario = v.code === MERAPI.code && getState().simulation.enabled
  const rec = scenario
    ? { ...baseline, radius_km: 7, text: RECOMMENDATION }
    : baseline
  const issued = scenario
    ? DEMO_TIME
    : hoursAgo(v.code === MERAPI.code ? 5 : 11)
  // Contoh F06: zona resmi Lewotobi masih 5 km (TIM 2024) sementara VAR terbaru menyebut 6 km.
  const zoneKm = ZONE_KM[v.code] ?? baseline.radius_km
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
      zoneKm > 0
        ? {
            NAMOBJ: v.name.toUpperCase(),
            REKOM:
              zoneKm === rec.radius_km
                ? rec.text
                : (ZONE_TEXT[v.code] ?? baseline.text),
            RADUM: zoneKm * 1000,
            TIM: ZONE_TIM[v.code] ?? '2024-01-16Z',
            THNREK: Number((ZONE_TIM[v.code] ?? '2024').slice(0, 4)),
            STSAPI: v.level,
          }
        : null,
    official_zone_geometry: zoneKm > 0 ? circle(v.lat, v.lng, zoneKm) : null,
    zone_mismatch:
      zoneKm > 0 && zoneKm !== rec.radius_km
        ? { var_radius_km: rec.radius_km, zone_radius_km: zoneKm }
        : null,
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
    handler: () =>
      ok(VOLCANOES, {
        sourceUpdatedAt: hoursAgo(1),
        simulated: getState().simulation.enabled,
      }),
  },
  {
    method: 'GET',
    path: '/api/public/volcanoes/:code',
    handler: ({ params }) => {
      const d = detail(params.code)
      return d
        ? ok(d, {
            sourceUpdatedAt: d.var_latest?.issued_at ?? null,
            simulated: getState().simulation.enabled,
          })
        : fail(404, 'not_found', 'Gunung tidak ditemukan.')
    },
  },
]
