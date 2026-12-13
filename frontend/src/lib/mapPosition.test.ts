import { expect, it } from 'vitest'
import { hasPosition } from './mapPosition'

it('tidak menempatkan kendaraan tanpa posisi di koordinat nol', () => {
  expect(hasPosition({ lat: null, lng: null })).toBe(false)
  expect(hasPosition({ lat: Number.NaN, lng: 110 })).toBe(false)
  expect(hasPosition({ lat: 120, lng: 110 })).toBe(false)
  expect(hasPosition({ lat: -7.6, lng: 110.4 })).toBe(true)
  expect(hasPosition({ lat: 0, lng: 110 })).toBe(true)
})
