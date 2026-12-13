import { mockLogistics } from '../logistics'
import { MERAPI, recommendationFor } from '../data/volcanoes'
import { RECOMMENDATION } from '../data/evacuation'
import roads from '../data/roads.json'
import { approvedBlocks, crossesBlock } from './roads'
import { turnInstructions } from '../geo'
import { fail, ok } from '../http'
import type { MockRoute } from '../router'
import { getState } from '../store'
import type { AlertDetail } from '../../types'

const district = {
  id: '3404170',
  name: 'Cangkringan',
  level: 'district' as const,
}
const baseText = recommendationFor('MER', 'Merapi', 3).text
function alert(): AlertDetail {
  const sim = getState().simulation.enabled
  const text = sim ? RECOMMENDATION : baseText
  return {
    id: 'A1F3',
    short_code: 'A1F3',
    source_type: 'VAR',
    title: 'Gunung Merapi · Laporan Aktivitas',
    volcano_code: 'MER',
    source_issued_at: '2026-12-12T02:12:00Z',
    excerpt: text,
    simulated: sim,
    text_verbatim: text,
    source_url: 'https://magma.esdm.go.id',
    detected_at: '2026-12-12T02:13:00Z',
    targets: [district],
  }
}

function alerts(): AlertDetail[] {
  const primary = {
    ...alert(),
    location: { lat: -7.5407, lng: 110.4457, label: 'Merapi' },
  }
  return [
    primary,
    {
      ...primary,
      id: 'EQ-DEMO',
      short_code: 'E2A1',
      source_type: 'EQ',
      volcano_code: null,
      title: 'Laporan gempa bumi selatan Jawa',
      source_issued_at: '2026-12-12T03:45:00Z',
      excerpt:
        'Skenario contoh gempa bumi untuk latihan pemantauan informasi wilayah.',
      text_verbatim:
        'Skenario contoh gempa bumi untuk latihan pemantauan informasi wilayah. Informasi tsunami mengikuti laporan resmi yang tersedia, tanpa prakiraan dari aplikasi.',
      source_url: '',
      location: { lat: -8.2, lng: 110.5, label: 'Selatan Jawa · contoh' },
    },
    {
      ...primary,
      id: 'GM-DEMO',
      short_code: '6A12',
      source_type: 'GM',
      volcano_code: null,
      title: 'Laporan gerakan tanah di Jawa Tengah',
      source_issued_at: '2026-12-12T01:25:00Z',
      excerpt:
        'Skenario contoh gerakan tanah untuk menunjukkan alur kabar dan koordinasi petugas.',
      text_verbatim:
        'Skenario contoh gerakan tanah untuk menunjukkan alur kabar dan koordinasi petugas. Lokasi dan kejadian ini merupakan data latihan sintetis.',
      source_url: '',
      location: { lat: -7.38, lng: 109.7, label: 'Jawa Tengah · contoh' },
    },
  ]
}
export const communityRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/regions/provinces',
    handler: () =>
      ok([{ id: '34', name: 'DI Yogyakarta', level: 'province' }], {
        disaster: false,
      }),
  },
  {
    method: 'GET',
    path: '/api/public/regions/provinces/:id/cities',
    handler: () =>
      ok([{ id: '3404', name: 'Sleman', level: 'city' }], { disaster: false }),
  },
  {
    method: 'GET',
    path: '/api/public/regions/cities/:id/districts',
    handler: () => ok([district], { disaster: false }),
  },
  {
    method: 'GET',
    path: '/api/public/alerts',
    handler: ({ query }) =>
      ok(
        !query.get('region_id') || query.get('region_id') === district.id
          ? alerts()
          : [],
        { simulated: getState().simulation.enabled },
      ),
  },
  {
    method: 'GET',
    path: '/api/public/alerts/:id',
    handler: ({ params }) => {
      const item = alerts().find((a) => a.id === params.id)
      return item
        ? ok(item, { simulated: getState().simulation.enabled })
        : fail(404, 'alert', 'Kabar tidak ditemukan.')
    },
  },
  {
    method: 'GET',
    path: '/api/public/subscribe/:id',
    handler: ({ params }) => {
      if (params.id !== district.id)
        return fail(404, 'region', 'Wilayah belum tersedia dalam contoh.')
      const topic = `gt-${getState().simulation.enabled ? 'sim-' : 'kec-'}${params.id}`
      return ok(
        { region: district, topic, ntfy_url: null, web_url: null },
        { disaster: false, simulated: getState().simulation.enabled },
      )
    },
  },
  {
    method: 'GET',
    path: '/api/public/location-check',
    handler: ({ query }) => {
      const lat = Number(query.get('lat')),
        lng = Number(query.get('lng'))
      if (
        !query.has('lat') ||
        !query.has('lng') ||
        !Number.isFinite(lat) ||
        !Number.isFinite(lng) ||
        lat < -11 ||
        lat > 6 ||
        lng < 95 ||
        lng > 141
      )
        return fail(
          422,
          'coordinates',
          'Lokasi di luar wilayah Indonesia atau koordinat tidak sah.',
        )
      const near = Math.hypot(lat - MERAPI.lat, lng - MERAPI.lng) < 0.15
      return ok(
        {
          point: { lat: Number(lat.toFixed(3)), lng: Number(lng.toFixed(3)) },
          district: near ? district : null,
          hazard: {
            provinsi: near ? 'DI YOGYAKARTA' : null,
            kab_kota: near ? 'SLEMAN' : null,
            volcano: near
              ? {
                  namobj: 'MERAPI',
                  remark:
                    'sering terlanda aliran awan panas, aliran lava, guguran batu pijar, gas beracun, dan lontaran batu pijar',
                  indga: 3,
                }
              : null,
            volcano_advisory: null,
            ground_movement: near
              ? { unsur: 'Tinggi', wilayah: 'Jawa Tengah' }
              : null,
            earthquake: near
              ? {
                  kelas: 'Kawasan Rawan Bencana Gempabumi Rendah',
                  namobj:
                    'Kawasan berpotensi terlanda goncangan gempabumi dengan skala intensitas antara V-VI MMI (Modified Mercally Intensity).',
                }
              : null,
            tsunami: null,
          },
          alerts: near ? alerts() : [],
        },
        { simulated: getState().simulation.enabled },
      )
    },
  },
  {
    method: 'GET',
    path: '/api/public/route',
    handler: ({ query }) => {
      const id = query.get('to') === 'argomulyo' ? 'argomulyo' : 'wukirsari'
      const mode = query.get('mode') ?? 'foot'
      if (!['foot', 'car', 'motor'].includes(mode))
        return fail(422, 'mode', 'Moda tidak dikenal.')
      const candidates =
        roads[`${id}_${mode === 'foot' ? 'foot' : 'car'}` as keyof typeof roads]
      // Jalan putus yang disetujui operator dihindari, seperti exclude_polygons di backend.
      const blocks = approvedBlocks()
      const r = candidates.find((c) => !crossesBlock(c.geometry.coordinates, blocks))
      if (!r)
        return fail(
          409,
          'blocked',
          'Belum ada rute alternatif terverifikasi untuk penutupan jalan ini. Ikuti arahan petugas.',
        )
      const name = id === 'wukirsari' ? 'Barak Pengungsian Wukirsari' : 'Balai Desa Argomulyo'
      return ok(
        {
          ...r,
          instructions: turnInstructions(r.geometry.coordinates, name),
          mode,
          origin_in_zone: true,
          destination: { shelter_id: id, name },
          note: 'Usulan rute. Ikuti arahan petugas di lapangan.',
        },
        { simulated: getState().simulation.enabled },
      )
    },
  },
  {
    method: 'POST',
    path: '/api/public/verify',
    handler: ({ body }) => {
      const b = (body ?? {}) as { text?: string; code?: string }
      const text = b.text?.trim()
      const found =
        b.code?.toUpperCase() === 'A1F3' ||
        text?.includes('Masyarakat agar') ||
        text === 'A1F3'
      return ok(
        {
          result: !found
            ? 'missing'
            : text && text !== 'A1F3' && text !== alert().text_verbatim
              ? 'changed'
              : 'match',
          expected: found ? alert().text_verbatim : null,
          report: 'MER-20261212-0600',
          issued_at: alert().source_issued_at,
        },
        { simulated: getState().simulation.enabled },
      )
    },
  },
  {
    method: 'GET',
    path: '/api/public/family-search',
    handler: ({ query }) => {
      const name = (query.get('name') ?? '').trim().toLowerCase()
      if (name.length < 3) return fail(422, 'name', 'Isi minimal tiga huruf.')
      return ok(
        getState().simulation.enabled
          ? getState()
              .operations.checkins.filter(
                (c) =>
                  c.searchable &&
                  !c.checked_out_at &&
                  c.head_name.toLowerCase().includes(name),
              )
              .map((c) => ({
                shelter_name: getState().operations.shelters.find(
                  (s) => s.id === c.shelter_id,
                )?.name,
                since: c.checked_in_at,
              }))
          : [],
        { disaster: false, simulated: getState().simulation.enabled },
      )
    },
  },
  {
    method: 'GET',
    path: '/api/ops/mesh/nodes',
    auth: ['admin', 'bpbd', 'desa'],
    handler: () =>
      ok(
        [
          {
            id: 'node-a',
            name: 'Glagaharjo',
            online: true,
            battery: 84,
            ack: getState().operations.deliveries.length > 0,
          },
          {
            id: 'node-b',
            name: 'Kepuharjo',
            online: true,
            battery: 62,
            ack: getState().operations.deliveries.length > 0,
          },
          {
            id: 'node-c',
            name: 'Umbulharjo',
            online: false,
            battery: 12,
            ack: false,
          },
        ],
        { simulated: getState().simulation.enabled, disaster: false },
      ),
  },
  {
    method: 'GET',
    path: '/api/ops/recovery/needs',
    auth: ['admin', 'bpbd'],
    handler: ({ query }) => {
      const days = Number(query.get('days') ?? '1')
      if (!Number.isInteger(days) || days < 1 || days > 30) return fail(422, 'days', 'Periode harus 1–30 hari.')
      return ok(mockLogistics(days, query.get('shelter_id')), { disaster: false, simulated: getState().simulation.enabled })
    },
  },
]
