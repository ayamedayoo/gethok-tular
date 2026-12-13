import { describe, expect, it } from 'vitest'
import { householdQr, verificationQr } from './qr'

describe('isi QR sesuai tujuan', () => {
  it('menerima kode dan tautan cek tanpa membuka URL', () => {
    expect(verificationQr(' a1f3 ')).toBe('A1F3')
    expect(verificationQr('https://example.org/gethok-tular/cek?code=a1f3')).toBe('A1F3')
    expect(verificationQr('https://example.org/cek?code=abcd1234')).toBe('ABCD1234')
  })
  it('menolak isi asing, URL eksekusi, dan kode yang terlalu panjang', () => {
    for (const raw of ['javascript:alert(1)', 'https://example.org/keluar?code=A1F3', 'a1f3ffffaaaa', '<script>', 'https://example.org/cek?code=pesan']) expect(verificationQr(raw)).toBeNull()
    expect(householdQr(' gt-2-081 ')).toBe('GT-2-081')
    expect(householdQr('https://example.org/cek?code=A1F3')).toBeNull()
  })
})
