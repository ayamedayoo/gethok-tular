import { describe, expect, it } from 'vitest'
import { movementLevel, mmiRange, sourceThreats } from './hazard'

describe('visualisasi keterangan sumber', () => {
  it('hanya menandai meter pada satu kelas yang tertulis eksplisit', () => {
    expect(movementLevel('Tinggi')).toBe(2)
    expect(movementLevel(' menengah ')).toBe(1)
    expect(movementLevel('Menengah–Tinggi')).toBeNull()
    expect(movementLevel('Berpotensi bergerak')).toBeNull()
    expect(movementLevel(null)).toBeNull()
  })
  it('membaca rentang MMI dalam laporan tanpa mengubah kalimat sumber', () => {
    const text =
      'Kawasan berpotensi terlanda goncangan gempabumi dengan skala intensitas antara V-VI MMI (Modified Mercally Intensity).'
    expect(mmiRange(text)).toEqual({ min: 5, max: 6, label: 'V–VI MMI' })
    expect(mmiRange('Intensitas VIII MMI')).toEqual({
      min: 8,
      max: 8,
      label: 'VIII MMI',
    })
  })
  it('tidak mengubah magnitudo atau rentang keliru menjadi intensitas', () => {
    expect(mmiRange('Magnitudo 5,2')).toBeNull()
    expect(mmiRange('XIII MMI')).toBeNull()
    expect(mmiRange('VI-IV MMI')).toBeNull()
    expect(mmiRange(null)).toBeNull()
  })
  it('menampilkan chip ancaman hanya jika kata itu ada pada sumber', () => {
    expect(sourceThreats('AWAN PANAS dan gas beracun')).toEqual([
      { key: 'awan panas', text: 'AWAN PANAS' },
      { key: 'gas beracun', text: 'gas beracun' },
    ])
    expect(sourceThreats('Informasi belum tersedia')).toEqual([])
    expect(sourceThreats('Tidak ada awan panas dan gas beracun.')).toEqual([])
  })
})
