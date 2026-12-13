import { beforeEach, describe, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { operationsRoutes } from './operations'
import { pickupRoutes } from './pickups'
import { communityRoutes } from './community'
import { publicRoutes } from './public'
import { MOCK_USERS } from '../users'
import { getState, resetMock } from '../store'
import type { Envelope, EvacProgress, HazardZone } from '../../types'

const table = compile([
  ...operationsRoutes,
  ...communityRoutes,
  ...pickupRoutes,
  ...publicRoutes,
])
const admin = MOCK_USERS[0]
const desa = MOCK_USERS[2]
const posko = MOCK_USERS[3]
function call(method: string, path: string, body = {}, user = admin) {
  return dispatch(table, method, path, body, user)
}
function sim() {
  return call('POST', '/api/ops/simulation', {
    enabled: true,
    scenario: 'merapi_5_7',
    confirm: true,
  })
}
function progress() {
  return (call('GET', '/api/ops/evac-progress').body as Envelope<EvacProgress>)
    .data
}
beforeEach(() => resetMock())
describe('alur evakuasi latihan', () => {
  it('menyamakan radius laporan latihan dengan kabar tanpa mengubah zona peta awal', () => {
    sim()
    const report = call('GET', '/api/public/volcanoes/MER').body as Envelope<
      import('../../types').VolcanoDetail
    >
    const alerts = call('GET', '/api/public/alerts').body as Envelope<
      import('../../types').AlertDetail[]
    >
    expect(report.data.var_latest?.recommendation).toBe(
      alerts.data[0].text_verbatim,
    )
    expect(report.data.zone_mismatch).toEqual({
      var_radius_km: 7,
      zone_radius_km: 5,
    })
    expect(report.data.official_zone?.RADUM).toBe(5000)
    expect(report.data.official_zone?.REKOM).toContain('radius 5 km')
    expect(report.simulated).toBe(true)
    call('POST', '/api/ops/simulation', { enabled: false, confirm: true })
    const normal = call('GET', '/api/public/volcanoes/MER').body as Envelope<
      import('../../types').VolcanoDetail
    >
    expect(normal.data.zone_mismatch).toBeNull()
    expect(normal.data.var_latest?.recommendation).toContain('radius 5 km')
  })
  it('mengharuskan autentikasi, peran, dan konfirmasi', () => {
    expect(
      dispatch(table, 'GET', '/api/ops/evac-progress', {}, null).status,
    ).toBe(401)
    expect(
      call('POST', '/api/ops/simulation', { enabled: true }, posko).status,
    ).toBe(403)
    expect(call('POST', '/api/ops/simulation', { enabled: true }).status).toBe(
      422,
    )
  })
  it('draf tidak memperluas episode, persetujuan menambahkan tepat 160 KK', () => {
    sim()
    expect(progress().totals.households).toBe(260)
    call('POST', '/api/ops/zones/zone-7/approve', { confirm: true })
    expect(progress().totals.households).toBe(420)
    expect(progress().totals.people).toBe(1388)
    expect(progress().totals.safe_households).toBe(260)
    expect(
      call('POST', '/api/ops/zones/zone-7/approve', { confirm: true }).status,
    ).toBe(409)
  })
  it('check-in menaikkan progres sekali saat permintaan diulang, checkout menurunkannya', () => {
    sim()
    call('POST', '/api/ops/zones/zone-7/approve', { confirm: true })
    const entry = {
      request_id: 'retry-test',
      household_code: 'GT-2-081',
      shelter_id: 'wukirsari',
      composition: {},
    }
    const result = call('POST', '/api/ops/checkins', entry, posko)
    const id = (result.body as Envelope<{ id: string }>).data.id
    expect(result.status).toBe(200)
    expect(progress().totals.safe_households).toBe(261)
    expect(call('POST', '/api/ops/checkins', entry, posko).status).toBe(200)
    expect(progress().totals.safe_households).toBe(261)
    call('POST', `/api/ops/checkins/${id}/checkout`, {}, posko)
    call('POST', `/api/ops/checkins/${id}/checkout`, {}, posko)
    expect(progress().totals.safe_households).toBe(260)
    expect(getState().operations.shelters[0].occupied).toBe(186)
  })

  it('memindahkan penghuni pengungsian dalam zona tanpa menggandakan okupansi', () => {
    sim()
    call('POST', '/api/ops/zones/zone-7/approve', { confirm: true })
    const before = getState().operations.shelters.find(
      (s) => s.id === 'glagaharjo',
    )!.occupied
    const result = call(
      'POST',
      '/api/ops/checkins',
      {
        request_id: 'move-test',
        household_code: 'GT-4-033',
        shelter_id: 'wukirsari',
        composition: {},
      },
      posko,
    )
    expect(result.status).toBe(200)
    expect(
      getState().operations.shelters.find((s) => s.id === 'glagaharjo')!
        .occupied,
    ).toBe(before - 3)
    expect(
      call(
        'POST',
        '/api/ops/checkins',
        {
          request_id: 'same-home',
          household_code: 'GT-4-033',
          shelter_id: 'argomulyo',
          composition: {},
        },
        posko,
      ).status,
    ).toBe(409)
  })
  it('melarang pengungsian dalam zona dan publik tidak memperoleh nama', () => {
    sim()
    call('POST', '/api/ops/zones/zone-7/approve', { confirm: true })
    expect(
      call(
        'POST',
        '/api/ops/checkins',
        { household_code: 'GT-2-081', shelter_id: 'glagaharjo' },
        posko,
      ).status,
    ).toBe(422)
    const result = dispatch(table, 'GET', '/api/public/shelters', {}, null)
    expect(JSON.stringify(result.body)).not.toContain('head_name')
    expect(
      dispatch(
        table,
        'GET',
        '/api/ops/evac-progress/merapi-7km/households',
        {},
        null,
      ).status,
    ).toBe(401)
  })
  it('laporan mandiri idempoten dan simulasi mati mengosongkan episode', () => {
    sim()
    const entry = { confirm: true }
    call('POST', '/api/ops/households/kk-1-80/self-evacuated', entry)
    call('POST', '/api/ops/households/kk-1-80/self-evacuated', entry)
    expect(progress().totals.safe_households).toBe(217)
    call('POST', '/api/ops/simulation', { enabled: false, confirm: true })
    expect(
      (call('GET', '/api/ops/evac-progress').body as Envelope<unknown>).data,
    ).toBeNull()
  })
  it('zona gambar manual: draf dari desa, dampak dihitung, hanya BPBD memutuskan', () => {
    const box = [[110.435, -7.595], [110.452, -7.595], [110.452, -7.61], [110.435, -7.61], [110.435, -7.595]]
    const open = call('POST', '/api/ops/zones', { volcano_code: 'MER', geometry: { type: 'Polygon', coordinates: [box.slice(0, 3)] } }, desa)
    expect(open.status).toBe(422)
    const created = call('POST', '/api/ops/zones', { volcano_code: 'mer', geometry: { type: 'Polygon', coordinates: [box] }, note: 'sempadan sungai' }, desa)
    expect(created.status).toBe(201)
    const zone = (created.body as Envelope<HazardZone>).data
    expect(zone).toMatchObject({ kind: 'manual', status: 'draf', volcano_code: 'MER' })
    const impact = call('GET', `/api/ops/zones/${zone.id}/impact`).body as Envelope<{ new_dusun: number; new_households: number }>
    expect(impact.data).toMatchObject({ new_dusun: 2, new_households: 75 })
    expect(call('POST', `/api/ops/zones/${zone.id}/approve`, { confirm: true }, desa).status).toBe(403)
    expect(call('POST', `/api/ops/zones/${zone.id}/approve`, { confirm: true }).status).toBe(200)
    expect(call('POST', `/api/ops/zones/${zone.id}/reject`, { confirm: true }).status).toBe(409)
    const shown = (dispatch(table, 'GET', '/api/public/zones', {}, null).body as Envelope<HazardZone[]>).data
    expect(shown.map((z) => z.id)).toContain(zone.id)
  })
})
