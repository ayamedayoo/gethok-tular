import { describe, expect, it } from 'vitest'
import { galatVersiLama } from './muatUlang'

describe('galatVersiLama', () => {
  it('mengenali berkas halaman yang hilang setelah rilis baru', () => {
    expect(galatVersiLama(new TypeError('Failed to fetch dynamically imported module: https://x/assets/KabarListPage-DCQGpB-Z.js'))).toBe(true)
    expect(galatVersiLama(new TypeError('Importing a module script failed.'))).toBe(true)
    expect(galatVersiLama(new Error('error loading dynamically imported module'))).toBe(true)
  })
  it('tidak menganggap galat lain sebagai versi lama', () => {
    expect(galatVersiLama(new Error('Data MAGMA belum tersedia'))).toBe(false)
    expect(galatVersiLama(null)).toBe(false)
  })
})
