import { describe, expect, it } from 'vitest'
import { wordDiff } from './wordDiff'

describe('wordDiff', () => {
  it('menandai angka radius yang diubah', () => {
    const parts = wordDiff('radius 7 km dari puncak', 'radius 2 km dari puncak')
    expect(parts.filter((p) => p.kind === 'removed').map((p) => p.text.trim())).toEqual(['7'])
    expect(parts.filter((p) => p.kind === 'added').map((p) => p.text.trim())).toEqual(['2'])
  })

  it('menyusun ulang kedua teks persis', () => {
    const a = 'Masyarakat agar tidak melakukan kegiatan\napa pun'
    const b = 'Masyarakat boleh melakukan kegiatan apa pun. Sebarkan!'
    const parts = wordDiff(a, b)
    expect(parts.filter((p) => p.kind !== 'added').map((p) => p.text).join('')).toBe(a)
    expect(parts.filter((p) => p.kind !== 'removed').map((p) => p.text).join('')).toBe(b)
  })

  it('teks sama tidak menghasilkan perubahan', () => {
    expect(wordDiff('Level III (Siaga)', 'Level III (Siaga)')).toEqual([
      { text: 'Level III (Siaga)', kind: 'same' },
    ])
  })
})
