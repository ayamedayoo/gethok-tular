import { EDUKASI, impactSample } from '../data/dampak'
import { MERAPI } from '../data/volcanoes'
import roads from '../data/roads.json'
import { circle, turnInstructions } from '../geo'
import { fail, ok } from '../http'
import type { MockRoute } from '../router'
import { getState } from '../store'

const LABEL_LATIHAN = 'LATIHAN — zona fiktif, bukan zona resmi. Ikuti rekomendasi PVMBG dan arahan BPBD.'
const SHELTERS = { wukirsari: 'Barak Pengungsian Wukirsari', argomulyo: 'Balai Desa Argomulyo' } as const

function distanceKm(lat1: number, lng1: number, lat2: number, lng2: number) {
  const r = Math.PI / 180
  const a =
    Math.sin(((lat2 - lat1) * r) / 2) ** 2 +
    Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(((lng2 - lng1) * r) / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(a))
}

export const dampakRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/impact',
    handler: () => {
      const simulated = getState().simulation.enabled
      return ok(impactSample(simulated), { simulated })
    },
  },
  {
    method: 'GET',
    path: '/api/public/edukasi',
    handler: () => ok(EDUKASI, { disaster: false }),
  },
  {
    method: 'GET',
    path: '/api/public/edukasi/latihan-rute',
    handler: ({ query }) => {
      const radius = Number(query.get('radius_km') ?? EDUKASI.latihan_rute.radius_km.default)
      const mode = query.get('mode') ?? 'foot'
      const { min, max } = EDUKASI.latihan_rute.radius_km
      if (!Number.isFinite(radius) || radius < min || radius > max)
        return fail(422, 'radius_km', `Radius latihan ${min}–${max} km.`)
      if (!['foot', 'motor', 'car'].includes(mode)) return fail(422, 'mode', 'Moda tidak dikenal.')
      // Mode contoh memakai titik kumpul Kalitengah Lor dan dua pengungsian contoh di luar lingkaran.
      const options = (Object.keys(SHELTERS) as (keyof typeof SHELTERS)[]).flatMap((id) => {
        const route = roads[`${id}_${mode === 'foot' ? 'foot' : 'car'}`][0]
        const [lng, lat] = route.geometry.coordinates[route.geometry.coordinates.length - 1]
        return distanceKm(MERAPI.lat, MERAPI.lng, lat, lng) > radius ? [{ id, route }] : []
      })
      if (!options.length)
        return fail(409, 'no_shelter', 'Tidak ada tempat pengungsian di luar zona latihan. Coba radius lebih kecil.')
      const best = options.sort((a, b) => a.route.duration_s - b.route.duration_s)[0]
      const zone = circle(MERAPI.lat, MERAPI.lng, radius)
      return ok(
        {
          geometry: best.route.geometry,
          distance_m: best.route.distance_m,
          duration_s: best.route.duration_s,
          mode,
          instructions: turnInstructions(best.route.geometry.coordinates, SHELTERS[best.id]),
          destination: { shelter_id: best.id, name: SHELTERS[best.id] },
          latihan: {
            label: LABEL_LATIHAN,
            volcano: { code: MERAPI.code, name: MERAPI.name },
            radius_km: radius,
            zone,
            status_resmi_saat_ini: MERAPI.level_text,
          },
        },
        { simulated: true },
      )
    },
  },
]
