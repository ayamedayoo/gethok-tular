/**
 * Dekoder Kentongan Suara Digital (16-FSK), pasangan `backend/app/dampak/gelombang.py`.
 *
 * 16 nada mulai 1875 Hz berjarak 125 Hz, simbol 100 ms, satu nada = 4 bit.
 * Bingkai: pembuka [15,0,15,0] → panjang (1 bita) → data ASCII → CRC-16/CCITT-FALSE.
 * Semua dihitung di HP: tidak ada audio yang dikirim ke server.
 */
export const F0 = 1875
export const DF = 125
export const N_TONES = 16
export const SYMBOL_S = 0.1
export const PREAMBLE = [15, 0, 15, 0]
const STEP_S = 0.005
const STEPS_PER_SYMBOL = Math.round(SYMBOL_S / STEP_S) // 20
const CORE_FRAC = 0.7
const MAX_LEN = 120

export function crc16(data: Uint8Array): number {
  let crc = 0xffff
  for (const b of data) {
    crc ^= b << 8
    for (let i = 0; i < 8; i++) {
      crc = crc & 0x8000 ? (crc << 1) ^ 0x1021 : crc << 1
      crc &= 0xffff
    }
  }
  return crc
}

/** Enkoder rujukan (dipakai test dan tombol "uji pengeras suara"). */
export function encode(text: string, rate = 16000): Float32Array<ArrayBuffer> {
  const data = new TextEncoder().encode(text.replace(/[^\x20-\x7e]/g, '')).slice(0, MAX_LEN)
  const c = crc16(data)
  const nib = (bytes: number[]) => bytes.flatMap((b) => [b >> 4, b & 0xf])
  const syms = [...PREAMBLE, ...nib([data.length]), ...nib([...data]), ...nib([c >> 8, c & 0xff])]
  const n = Math.round(SYMBOL_S * rate)
  const fade = Math.round(0.008 * rate)
  const lead = Math.round(0.3 * rate)
  const out = new Float32Array(lead * 2 + syms.length * n)
  syms.forEach((k, s) => {
    const f = F0 + DF * k
    for (let i = 0; i < n; i++) {
      let env = 1
      if (i < fade) env = 0.5 - 0.5 * Math.cos((Math.PI * i) / (fade - 1))
      else if (i >= n - fade) env = 0.5 - 0.5 * Math.cos((Math.PI * (n - 1 - i)) / (fade - 1))
      out[lead + s * n + i] = 0.6 * env * Math.sin((2 * Math.PI * f * i) / rate)
    }
  })
  return out
}

export type Decoded = { text: string; at: number }

/**
 * Dekoder aliran: masukkan potongan sampel mikrofon berapa pun panjangnya lewat `push`.
 * Tiap 5 ms dihitung daya 16 nada (Goertzel berjendela Hann) atas jendela 70 ms;
 * pencarian pembuka dan pembacaan simbol memakai tabel daya itu.
 */
export class DengarDecoder {
  private readonly rate: number
  private readonly step: number
  private readonly core: number
  private readonly offSteps: number
  private readonly win: Float32Array
  private readonly coef: Float64Array
  private buf: Float32Array
  private bufStart = 0 // indeks sampel absolut buf[0]
  private nextStep = 0 // indeks langkah berikutnya yang belum dihitung
  private powers: Float64Array[] = []
  private powersStart = 0 // indeks langkah powers[0]
  private readonly maxSteps: number

  constructor(rate: number) {
    this.rate = rate
    this.step = Math.round(STEP_S * rate)
    this.core = Math.round(SYMBOL_S * rate * CORE_FRAC)
    const offSamples = Math.floor((Math.round(SYMBOL_S * rate) - this.core) / 2)
    this.offSteps = offSamples / this.step
    this.win = new Float32Array(this.core)
    for (let i = 0; i < this.core; i++)
      this.win[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (this.core - 1))
    this.coef = new Float64Array(N_TONES)
    for (let k = 0; k < N_TONES; k++)
      this.coef[k] = 2 * Math.cos((2 * Math.PI * (F0 + DF * k)) / rate)
    this.buf = new Float32Array(0)
    // bingkai terpanjang: 4 + 2 + 240 + 4 simbol
    this.maxSteps = (PREAMBLE.length + 2 + MAX_LEN * 2 + 4 + 4) * STEPS_PER_SYMBOL
  }

  private power(start: number): Float64Array {
    const out = new Float64Array(N_TONES)
    const s0 = start - this.bufStart
    for (let k = 0; k < N_TONES; k++) {
      let q1 = 0
      let q2 = 0
      const c = this.coef[k]
      for (let i = 0; i < this.core; i++) {
        const q0 = c * q1 - q2 + this.buf[s0 + i] * this.win[i]
        q2 = q1
        q1 = q0
      }
      out[k] = q1 * q1 + q2 * q2 - c * q1 * q2
    }
    return out
  }

  /** Daya pada langkah absolut `s` (atau null bila belum/tidak lagi tersedia). */
  private at(s: number): Float64Array | null {
    const i = Math.round(s) - this.powersStart
    return i >= 0 && i < this.powers.length ? this.powers[i] : null
  }

  push(samples: Float32Array): Decoded | null {
    const merged = new Float32Array(this.buf.length + samples.length)
    merged.set(this.buf)
    merged.set(samples, this.buf.length)
    this.buf = merged
    const end = this.bufStart + this.buf.length
    while (this.nextStep * this.step + this.core <= end) {
      this.powers.push(this.power(this.nextStep * this.step))
      this.nextStep++
    }
    // buang riwayat lama
    const drop = this.powers.length - this.maxSteps
    if (drop > 0) {
      this.powers = this.powers.slice(drop)
      this.powersStart += drop
    }
    const keepFrom = (this.nextStep * this.step) - this.bufStart
    if (keepFrom > 0) {
      this.buf = this.buf.slice(keepFrom)
      this.bufStart += keepFrom
    }
    return this.tryDecode()
  }

  private sym(i0: number, k: number): number {
    const p = this.at(i0 + k * STEPS_PER_SYMBOL + this.offSteps)
    if (!p) return -1
    let best = 0
    for (let j = 1; j < N_TONES; j++) if (p[j] > p[best]) best = j
    return best
  }

  private tryDecode(): Decoded | null {
    const last = this.powersStart + this.powers.length
    let bestScore = 0
    let bestI = -1
    for (let i0 = this.powersStart; i0 + (PREAMBLE.length + 2) * STEPS_PER_SYMBOL < last; i0++) {
      let score = 0
      for (let k = 0; k < PREAMBLE.length; k++) {
        const p = this.at(i0 + k * STEPS_PER_SYMBOL + this.offSteps)
        if (!p) {
          score = 0
          break
        }
        let tot = 0
        for (const v of p) tot += v
        score += tot > 0 ? p[PREAMBLE[k]] / tot : 0
      }
      // ambil pembuka paling awal yang kuat, supaya bingkai yang sudah lengkap dibaca lebih dulu
      if (score > 0.6 * PREAMBLE.length && score > bestScore) {
        bestScore = score
        bestI = i0
      } else if (bestI >= 0 && i0 > bestI + STEPS_PER_SYMBOL) break
    }
    if (bestI < 0) return null
    let k = PREAMBLE.length
    const hi = this.sym(bestI, k)
    const lo = this.sym(bestI, k + 1)
    if (hi < 0 || lo < 0) return null
    const len = (hi << 4) | lo
    if (len > MAX_LEN) {
      this.forget(bestI + STEPS_PER_SYMBOL)
      return null
    }
    k += 2
    const need = k + 2 * len + 4
    if (bestI + need * STEPS_PER_SYMBOL + this.offSteps >= last) return null // bingkai belum lengkap
    const data = new Uint8Array(len)
    for (let j = 0; j < len; j++)
      data[j] = (this.sym(bestI, k + 2 * j) << 4) | this.sym(bestI, k + 2 * j + 1)
    k += 2 * len
    const got =
      (this.sym(bestI, k) << 12) | (this.sym(bestI, k + 1) << 8) | (this.sym(bestI, k + 2) << 4) | this.sym(bestI, k + 3)
    this.forget(got === crc16(data) ? bestI + need * STEPS_PER_SYMBOL : bestI + STEPS_PER_SYMBOL)
    if (got !== crc16(data)) return null
    return { text: new TextDecoder().decode(data), at: (bestI * this.step) / this.rate }
  }

  private forget(untilStep: number) {
    const n = Math.min(this.powers.length, Math.max(0, Math.round(untilStep) - this.powersStart))
    this.powers = this.powers.slice(n)
    this.powersStart += n
  }
}

export type KabarDengar = {
  kode: string
  gunung: string
  waktu: string
  wilayah: string
  simulasi: boolean
}

/** GT|<kode>|<gunung>|<waktu>|<kecamatan>[|SIM] */
export function parsePayload(text: string): KabarDengar | null {
  const p = text.split('|')
  if (p[0] !== 'GT' || p.length < 5) return null
  return { kode: p[1], gunung: p[2], waktu: p[3], wilayah: p[4], simulasi: p[5] === 'SIM' }
}
