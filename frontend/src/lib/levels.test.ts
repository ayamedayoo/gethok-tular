import { describe, expect, it } from 'vitest'
import { byLevelThenName, ROMAWI } from './levels'
import { formatDurasi, formatJam, formatWaktu } from './time'

describe('levels', () => {
  it('memetakan angka level dari API ke angka Romawi', () => {
    expect([1, 2, 3, 4].map((n) => ROMAWI[n as 1 | 2 | 3 | 4])).toEqual(['I', 'II', 'III', 'IV'])
  })

  it('mengurutkan level tertinggi dulu, lalu nama (PRD F02)', () => {
    const list = [
      { name: 'Semeru', level: 2 as const },
      { name: 'Agung', level: 1 as const },
      { name: 'Merapi', level: 3 as const },
      { name: 'Ibu', level: 2 as const },
    ]
    expect([...list].sort(byLevelThenName).map((v) => v.name)).toEqual(['Merapi', 'Ibu', 'Semeru', 'Agung'])
  })
})

describe('waktu', () => {
  it('menulis jam dalam WIB dengan titik', () => {
    expect(formatJam('2026-12-12T12:40:00Z')).toBe('19.40 WIB')
    expect(formatWaktu('2026-12-12T12:40:00Z')).toBe('12 Des 2026, 19.40 WIB')
  })

  it('menulis durasi dalam jam dan menit', () => {
    expect(formatDurasi(45 * 60)).toBe('45 menit')
    expect(formatDurasi(3 * 3600 + 20 * 60)).toBe('3 jam 20 menit')
    expect(formatDurasi(2 * 3600)).toBe('2 jam')
  })
})
