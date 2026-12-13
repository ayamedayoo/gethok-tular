import { beforeEach, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { operationsRoutes } from './operations'
import { communityRoutes } from './community'
import { pickupRoutes } from './pickups'
import { MOCK_USERS } from '../users'
import { getState, resetMock } from '../store'
import type { Checkin, Envelope, LogisticsNeeds } from '../../types'
import { logisticsCsv } from '../../../lib/logistics'

const table = compile([...operationsRoutes, ...communityRoutes, ...pickupRoutes])
const call = (method: string, path: string, body: unknown = {}, user = MOCK_USERS[0]) => dispatch(table, method, path, body, user)
beforeEach(() => {
  resetMock()
  call('POST', '/api/ops/simulation', { enabled: true, scenario: 'merapi_5_7', confirm: true })
})
const entry = () => ({ request_id: 'manual-01', shelter_id: 'wukirsari', head_name: 'Keluarga Contoh', people: 4, composition: { balita: 1, lansia: 1 }, searchable: false })

it('kedatangan tanpa kode menaikkan okupansi tanpa mengklaim KK terdaftar aman; kirim ulang tidak menggandakan', () => {
  const occupied = getState().operations.shelters.find((s) => s.id === 'wukirsari')!.occupied
  const before = getState().operations.households.filter((h) => h.status === 'aman').length
  const result = call('POST', '/api/ops/checkins', entry())
  expect(result.status).toBe(200)
  const c = (result.body as Envelope<Checkin>).data
  expect(c.household_code).toBeNull()
  expect(c.people).toBe(4)
  call('POST', '/api/ops/checkins', entry())
  expect(getState().operations.shelters.find((s) => s.id === 'wukirsari')!.occupied).toBe(occupied + 4)
  expect(getState().operations.households.filter((h) => h.status === 'aman')).toHaveLength(before)
  call('POST', `/api/ops/checkins/${c.id}/checkout`)
  expect(getState().operations.shelters.find((s) => s.id === 'wukirsari')!.occupied).toBe(occupied)
})

it('menolak komposisi melebihi anggota dan bilangan pecahan', () => {
  expect(call('POST', '/api/ops/checkins', { ...entry(), people: 1 }).status).toBe(422)
  expect(call('POST', '/api/ops/checkins', { ...entry(), people: 1.5 }).status).toBe(422)
})

it('logistik mengikuti periode dan komposisi, sementara barang sekali pemberian tetap', () => {
  call('POST', '/api/ops/checkins', entry())
  const get = (days: number) => (call('GET', `/api/ops/recovery/needs?days=${days}&shelter_id=wukirsari`).body as Envelope<LogisticsNeeds>).data
  const one = get(1), seven = get(7)
  expect(seven.days).toBe(7)
  expect(seven.shelters).toHaveLength(1)
  const item = (data: LogisticsNeeds, key: string) => data.shelters[0].items.find((i) => i.key === key)!.jumlah
  expect(item(seven, 'air_minum')).toBe(item(one, 'air_minum') * 7)
  expect(item(seven, 'popok')).toBe(42)
  expect(item(seven, 'selimut')).toBe(item(one, 'selimut'))
  expect(item(seven, 'obat_lansia')).toBe(1)
  expect(seven.shelters[0].items.find((it) => it.key === 'masker')).toBeUndefined()
  const csv = logisticsCsv(seven, true)
  expect(csv).toContain('"Popok bayi","42","buah"')
  expect(csv).toContain('SIMULASI — BUKAN DATA RESMI')
  expect(csv).not.toContain('Keluarga Contoh')
  expect(call('GET', '/api/ops/recovery/needs?days=0').status).toBe(422)
  expect(call('GET', '/api/ops/recovery/needs', {}, MOCK_USERS[3]).status).toBe(403)
})

it('data armada menjaga posisi kosong dan membatasi akses posko', () => {
  expect(call('GET', '/api/ops/vehicles', {}, MOCK_USERS[3]).status).toBe(403)
  expect((call('GET', '/api/ops/vehicles').body as Envelope<unknown[]>).data).toHaveLength(3)
})
