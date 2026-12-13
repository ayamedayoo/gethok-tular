import { describe, expect, it } from 'vitest'
import { ashDirection } from './ashDirection'

describe('arah eksplisit VONA', () => {
  it('menunjuk ke arah gerak, bukan asal angin', () => {
    expect(ashDirection('Ash cloud moving to east.')).toEqual({ bearing: 90, label: 'Timur' })
    expect(ashDirection('Ash cloud is moving to the west-northwest.')).toMatchObject({ bearing: 292.5 })
    expect(ashDirection('barat daya')).toMatchObject({ bearing: 225 })
    expect(ashDirection('north')).toMatchObject({ bearing: 0 })
  })
  it('tidak menebak pada kalimat ambigu atau tanpa arah', () => {
    for (const value of [null, '', 'Ash cloud not observed.', 'Wind from east.', 'Ash cloud moving to east and southeast.', 'Ash cloud may move to north.']) expect(ashDirection(value)).toBeNull()
  })
})
