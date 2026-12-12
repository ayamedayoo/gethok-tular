import { beforeEach, describe, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { operationsRoutes } from './operations'
import { pickupRoutes } from './pickups'
import { communityRoutes } from './community'
import { MOCK_USERS } from '../users'
import { getState, resetMock } from '../store'
import type { Envelope, EvacProgress } from '../../types'

const table = compile([
  ...operationsRoutes,
  ...communityRoutes,
  ...pickupRoutes,
])
const admin = MOCK_USERS[0]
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
})
