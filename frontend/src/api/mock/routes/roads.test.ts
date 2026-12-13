import { beforeEach, describe, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { communityRoutes } from './community'
import { operationsRoutes } from './operations'
import { roadRoutes } from './roads'
import { MOCK_USERS } from '../users'
import { resetMock } from '../store'
import { DEMO_BLOCK_POINT } from '../data/evacuation'
import type { Envelope, MeshReport, RoadBlock, RouteResult } from '../../types'

const table = compile([...operationsRoutes, ...communityRoutes, ...roadRoutes])
const [admin, , desa] = MOCK_USERS
const call = (method: string, path: string, body: unknown = {}, user = admin) =>
  dispatch(table, method, path, body, user)
const sim = () =>
  call('POST', '/api/ops/simulation', { enabled: true, scenario: 'merapi_5_7', confirm: true })
const route = () =>
  (call('GET', '/api/public/route?from=-7.584,110.458&to=auto&mode=foot').body as Envelope<RouteResult>).data
const blocks = () => (call('GET', '/api/ops/road-blocks').body as Envelope<RoadBlock[]>).data

beforeEach(() => resetMock())

describe('jalan putus', () => {
  it('laporan node hanya muncul saat latihan dan belum mengubah rute sebelum diverifikasi', () => {
    expect(blocks()).toHaveLength(0)
    const before = route()
    sim()
    const reports = (call('GET', '/api/ops/mesh/reports').body as Envelope<MeshReport[]>).data
    const fromNode = reports.find((r) => r.code === 3)
    expect(fromNode?.road_block_id).toBe('rb-mesh-1')
    expect(blocks()[0]).toMatchObject({ source: 'mesh', status: 'perlu_verifikasi' })
    expect(route().distance_m).toBe(before.distance_m)
  })

  it('rute pindah ke jalur alternatif setelah BPBD menyetujui, dan kembali saat ruas dibuka', () => {
    sim()
    const before = route()
    expect(call('POST', '/api/ops/road-blocks/rb-mesh-1/approve', {}).status).toBe(422)
    expect(call('POST', '/api/ops/road-blocks/rb-mesh-1/approve', { confirm: true }).status).toBe(200)
    const after = route()
    expect(after.distance_m).not.toBe(before.distance_m)
    expect(after.note).toBe('Usulan rute. Ikuti arahan petugas di lapangan.')
    call('POST', '/api/ops/road-blocks/rb-mesh-1/open', { confirm: true })
    expect(route().distance_m).toBe(before.distance_m)
  })

  it('perangkat desa melapor, tidak bisa menyetujui sendiri', () => {
    const made = call('POST', '/api/ops/road-blocks', { ...DEMO_BLOCK_POINT, note: 'Jembatan tertimbun' }, desa)
    expect(made.status).toBe(201)
    const block = (made.body as Envelope<RoadBlock>).data
    expect(block.status).toBe('perlu_verifikasi')
    expect(call('POST', `/api/ops/road-blocks/${block.id}/approve`, { confirm: true }, desa).status).toBe(403)
  })

  it('penutupan oleh BPBD langsung berlaku', () => {
    const before = route()
    const made = call('POST', '/api/ops/road-blocks', DEMO_BLOCK_POINT)
    expect((made.body as Envelope<RoadBlock>).data.status).toBe('disetujui')
    expect(route().distance_m).not.toBe(before.distance_m)
  })

  it('laporan node bisa ditandai selesai', () => {
    sim()
    const res = call('POST', '/api/ops/mesh/reports/mr-2/handle')
    expect((res.body as Envelope<MeshReport>).data.handled_at).not.toBeNull()
    const open = (call('GET', '/api/ops/mesh/reports?open_only=true').body as Envelope<MeshReport[]>).data
    expect(open.map((r) => r.id)).not.toContain('mr-2')
  })
})
