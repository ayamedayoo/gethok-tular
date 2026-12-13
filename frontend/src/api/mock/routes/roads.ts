import type { LineString } from 'geojson'
import type { MeshReport, RoadBlock, RoadBlockStatus } from '../../types'
import type { DemoMeshReport, DemoRoadBlock } from '../data/evacuation'
import { distanceToLineM, segmentAt } from '../geo'
import { fail, ok } from '../http'
import type { MockRoute } from '../router'
import { getState, update } from '../store'

/** Sama dengan backend: rute menjauhi jalan putus yang disetujui sejauh 50 m. */
export const BLOCK_BUFFER_M = 50

const active = () => getState().simulation.enabled
const visible = <T extends { simulated: boolean }>(rows: T[]) =>
  rows.filter((r) => !r.simulated || active())
function strip<T extends { simulated: boolean }>(row: T): Omit<T, 'simulated'> {
  const copy: Partial<T> = { ...row }
  delete copy.simulated
  return copy as Omit<T, 'simulated'>
}

const ACTIONS: Record<string, RoadBlockStatus> = {
  approve: 'disetujui',
  reject: 'ditolak',
  open: 'dibuka',
}

/** Jalan putus yang sudah disetujui dan sedang berlaku. Dipakai juga oleh rute contoh. */
export function approvedBlocks(): LineString[] {
  return visible(getState().operations.roadBlocks)
    .filter((b) => b.status === 'disetujui' && b.geometry)
    .map((b) => b.geometry as LineString)
}

export function crossesBlock(route: number[][], blocks: LineString[]): boolean {
  return blocks.some((b) =>
    b.coordinates.some((p) => distanceToLineM(p, route) < BLOCK_BUFFER_M),
  )
}

export const roadRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/ops/road-blocks',
    auth: ['admin', 'bpbd', 'desa'],
    handler: ({ query }) => {
      const status = query.get('status')
      const rows = visible(getState().operations.roadBlocks)
        .filter((b) => !status || b.status === status)
        .map(strip)
      return ok<RoadBlock[]>(rows, { simulated: active(), disaster: false })
    },
  },
  {
    method: 'POST',
    path: '/api/ops/road-blocks',
    auth: ['admin', 'bpbd', 'desa'],
    handler: ({ body, user }) => {
      const { lat, lng, note } = (body ?? {}) as { lat?: number; lng?: number; note?: string }
      if (typeof lat !== 'number' || typeof lng !== 'number')
        return fail(422, 'invalid', 'isi geometri garis atau titik lat/lng')
      if (lat < -11 || lat > 6 || lng < 95 || lng > 141)
        return fail(422, 'invalid', 'geometri di luar Indonesia atau terlalu panjang')
      const block: DemoRoadBlock = {
        id: `rb-${Date.now().toString(36)}`,
        source: 'operator',
        // Laporan perangkat desa perlu diverifikasi BPBD, sama seperti backend.
        status: user?.role === 'desa' ? 'perlu_verifikasi' : 'disetujui',
        note: (note ?? '').slice(0, 300),
        geometry: segmentAt(lat, lng),
        created_at: new Date().toISOString(),
        simulated: active(),
      }
      update((s) => ({
        ...s,
        operations: { ...s.operations, roadBlocks: [block, ...s.operations.roadBlocks] },
      }))
      return { ...ok<RoadBlock>(strip(block), { simulated: active(), disaster: false }), status: 201 }
    },
  },
  {
    method: 'POST',
    path: '/api/ops/road-blocks/:id/:action',
    auth: ['admin', 'bpbd'],
    handler: ({ params, body }) => {
      const status = ACTIONS[params.action]
      if (!status) return fail(422, 'invalid', 'Aksi tidak dikenal.')
      if ((body as { confirm?: boolean } | null)?.confirm !== true)
        return fail(422, 'confirm_required', 'Konfirmasi diperlukan (confirm: true).')
      const found = getState().operations.roadBlocks.find((b) => b.id === params.id)
      if (!found) return fail(404, 'not_found', 'jalan putus tidak ditemukan')
      const next = { ...found, status }
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          roadBlocks: s.operations.roadBlocks.map((b) => (b.id === found.id ? next : b)),
        },
      }))
      return ok<RoadBlock>(strip(next), { simulated: active(), disaster: false })
    },
  },
  {
    method: 'GET',
    path: '/api/ops/mesh/reports',
    auth: ['admin', 'bpbd', 'desa'],
    handler: ({ query }) => {
      const openOnly = query.get('open_only') === 'true'
      const rows = visible(getState().operations.meshReports)
        .filter((r) => !openOnly || !r.handled_at)
        .map(strip)
      return ok<MeshReport[]>(rows, { simulated: active(), disaster: false })
    },
  },
  {
    method: 'POST',
    path: '/api/ops/mesh/reports/:id/handle',
    auth: ['admin', 'bpbd', 'desa'],
    handler: ({ params }) => {
      const found = getState().operations.meshReports.find((r) => r.id === params.id)
      if (!found) return fail(404, 'not_found', 'laporan tidak ditemukan')
      const next: DemoMeshReport = { ...found, handled_at: new Date().toISOString() }
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          meshReports: s.operations.meshReports.map((r) => (r.id === found.id ? next : r)),
        },
      }))
      return ok<MeshReport>(strip(next), { simulated: active(), disaster: false })
    },
  },
]
