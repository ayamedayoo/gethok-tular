import { describe, expect, it } from 'vitest'
import { contextualPath } from './context'

describe('pemisahan sumber saat latihan', () => {
  it('memakai daftar dan detail latihan tanpa mengubah parameter wilayah', () => {
    expect(contextualPath('/api/public/alerts?region_id=3404170', true))
      .toBe('/api/public/sim/alerts?region_id=3404170')
    expect(contextualPath('/api/public/volcanoes/MER', true)).toBe('/api/public/sim/volcanoes/MER')
    expect(contextualPath('/api/public/alerts/abc', true)).toBe('/api/public/sim/alerts/abc')
    expect(contextualPath('/api/public/subscribe/3404170', true))
      .toBe('/api/public/subscribe/3404170?simulated=true')
  })
  it('mempertahankan sumber biasa dan endpoint operasional', () => {
    expect(contextualPath('/api/public/alerts', false)).toBe('/api/public/alerts')
    expect(contextualPath('/api/ops/checkins', true)).toBe('/api/ops/checkins')
    expect(contextualPath('/api/public/sim/state', true)).toBe('/api/public/sim/state')
  })
})
