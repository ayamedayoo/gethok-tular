import { describe, expect, it } from 'vitest'
import { DengarDecoder, crc16, encode, parsePayload } from './dengar'

const MSG = 'GT|A1F3C2D4|MERAPI|13/12 12:00|3404170'

function noisy(x: Float32Array, seed: number, amp: number) {
  let s = seed
  const rnd = () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff
    return s / 0x7fffffff - 0.5
  }
  const lead = 777
  const out = new Float32Array(x.length + lead)
  for (let i = 0; i < out.length; i++) {
    const j = i - lead
    const echo = j >= 2400 ? 0.4 * x[j - 2400] : 0
    out[i] = (j >= 0 ? 0.3 * x[j] + 0.3 * echo : 0) + amp * rnd()
  }
  return out
}

function feed(dec: DengarDecoder, x: Float32Array, chunk = 4096) {
  const found: string[] = []
  for (let i = 0; i < x.length; i += chunk) {
    const r = dec.push(x.subarray(i, i + chunk))
    if (r) found.push(r.text)
  }
  return found
}

describe('dengar', () => {
  it('crc sesuai nilai cek standar', () => {
    expect(crc16(new TextEncoder().encode('123456789'))).toBe(0x29b1)
  })

  it('membaca bingkai dari mikrofon 48 kHz dengan gema dan derau', () => {
    const x = noisy(encode(MSG, 48000), 1, 0.08)
    expect(feed(new DengarDecoder(48000), x)).toEqual([MSG])
  })

  it('membaca pada 44,1 kHz dan potongan kecil', () => {
    const x = noisy(encode(MSG, 44100), 2, 0.05)
    expect(feed(new DengarDecoder(44100), x, 512)).toEqual([MSG])
  })

  it('derau saja tidak menghasilkan pesan', () => {
    const x = noisy(new Float32Array(48000 * 8), 3, 0.3)
    expect(feed(new DengarDecoder(48000), x)).toEqual([])
  })

  it('mengurai isi pesan', () => {
    expect(parsePayload(MSG + '|SIM')).toEqual({
      kode: 'A1F3C2D4', gunung: 'MERAPI', waktu: '13/12 12:00', wilayah: '3404170', simulasi: true,
    })
    expect(parsePayload('acak')).toBeNull()
  })
})
