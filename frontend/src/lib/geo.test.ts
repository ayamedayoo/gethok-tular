import { describe, expect, it } from 'vitest'
import { distanceKm, insideZone } from './geo'
describe('geometri lokasi', () => {
  it('menghitung jarak dengan titik identik dan lintang bumi', () => {
    expect(distanceKm({ lat: 0, lng: 0 }, { lat: 0, lng: 0 })).toBe(0)
    expect(distanceKm({ lat: 0, lng: 0 }, { lat: 1, lng: 0 })).toBeCloseTo(
      111.195,
      2,
    )
  })
  it('menghormati lubang pada poligon dan beberapa pulau', () => {
    const geometry = {
      type: 'Polygon' as const,
      coordinates: [
        [
          [0, 0],
          [10, 0],
          [10, 10],
          [0, 10],
          [0, 0],
        ],
        [
          [4, 4],
          [6, 4],
          [6, 6],
          [4, 6],
          [4, 4],
        ],
      ],
    }
    expect(insideZone(2, 2, geometry)).toBe(true)
    expect(insideZone(5, 5, geometry)).toBe(false)
    expect(
      insideZone(20, 20, {
        type: 'MultiPolygon',
        coordinates: [geometry.coordinates],
      }),
    ).toBe(false)
  })
})
