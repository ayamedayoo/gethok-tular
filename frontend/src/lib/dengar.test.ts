import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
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

// ---- interoperabilitas: WAV buatan backend Python, diputar speaker, direkam mikrofon peramban ----
function bacaWav(path: string): { x: Float32Array; rate: number } {
  const b = readFileSync(path)
  const dv = new DataView(b.buffer, b.byteOffset, b.byteLength)
  let p = 12
  let rate = 0
  while (p + 8 <= dv.byteLength) {
    const id = String.fromCharCode(b[p], b[p + 1], b[p + 2], b[p + 3])
    const size = dv.getUint32(p + 4, true)
    if (id === 'fmt ') rate = dv.getUint32(p + 12, true)
    if (id === 'data') {
      const n = size / 2
      const x = new Float32Array(n)
      for (let i = 0; i < n; i++) x[i] = dv.getInt16(p + 8 + i * 2, true) / 32768
      return { x, rate }
    }
    p += 8 + size + (size % 2)
  }
  throw new Error('WAV tanpa data')
}

/** Putar ulang pada laju lain dengan selisih jam pemutar/perekam (ppm), interpolasi linear. */
function putarUlang(x: Float32Array, rIn: number, rOut: number, ppm: number) {
  const step = (rIn / rOut) * (1 + ppm / 1e6)
  const n = Math.floor((x.length - 1) / step)
  const out = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    const t = i * step
    const k = Math.floor(t)
    out[i] = x[k] + (x[k + 1] - x[k]) * (t - k)
  }
  return out
}

describe('dengar x gelombang.py', () => {
  const wav = bacaWav(join(dirname(fileURLToPath(import.meta.url)), '__fixtures__', 'kentongan_py_16k.wav'))
  const PESAN_PY = 'GT|A1F3C2D4|MERAPI|13/12 16:20|3404170|SIM'

  it('membaca WAV dari backend pada mikrofon 48 kHz dengan selisih jam 300 ppm', () => {
    expect(wav.rate).toBe(16000)
    const x = noisy(putarUlang(wav.x, wav.rate, 48000, 300), 5, 0.06)
    expect(feed(new DengarDecoder(48000), x)).toEqual([PESAN_PY])
    expect(parsePayload(PESAN_PY)?.simulasi).toBe(true)
  })

  it('membaca pada 44,1 kHz dengan selisih jam -300 ppm', () => {
    const x = noisy(putarUlang(wav.x, wav.rate, 44100, -300), 6, 0.06)
    expect(feed(new DengarDecoder(44100), x, 1024)).toEqual([PESAN_PY])
  })
})
