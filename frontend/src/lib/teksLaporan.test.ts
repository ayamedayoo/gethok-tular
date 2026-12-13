import { describe, expect, it } from 'vitest'
import { teksLaporan } from './teksLaporan'

describe('teksLaporan', () => {
  it('mengubah paragraf HTML dari MAGMA menjadi baris teks', () => {
    const asli =
      '<p style="text-align: justify;">1. Masyarakat diimbau untuk tetap tenang.</p>\n<p style="text-align: justify;">2. Periksa bangunan &amp; jalur evakuasi.</p>\n<p>&nbsp;</p>'
    expect(teksLaporan(asli)).toBe('1. Masyarakat diimbau untuk tetap tenang.\n2. Periksa bangunan & jalur evakuasi.')
  })
  it('membiarkan teks biasa apa adanya', () => {
    const biasa = 'Masyarakat tidak melakukan kegiatan dalam radius 3 km.\nBaris kedua.'
    expect(teksLaporan(biasa)).toBe(biasa)
  })
  it('aman untuk nilai kosong', () => {
    expect(teksLaporan(null)).toBe('')
  })
})
