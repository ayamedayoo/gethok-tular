import type { VolcanoLevel } from '../api/types'

/**
 * Pemetaan tampilan untuk angka level dari API. Tidak ada logika yang menghitung level:
 * angka dan teks level selalu datang dari sumber (PRD R10).
 */
export const ROMAWI: Record<VolcanoLevel | 0, string> = {
  0: '—',
  1: 'I',
  2: 'II',
  3: 'III',
  4: 'IV',
}

export const LEVEL_STYLE: Record<
  VolcanoLevel | 0,
  { fill: string; soft: string; ring: string; hex: string }
> = {
  0: {
    fill: 'bg-abu-2 text-batu',
    soft: 'bg-abu',
    ring: 'border-garis',
    hex: '#737983',
  },
  1: {
    fill: 'bg-level-1 text-level-1-teks',
    soft: 'bg-level-1-muda',
    ring: 'border-level-1',
    hex: '#2e7d32',
  },
  2: {
    fill: 'bg-level-2 text-level-2-teks',
    soft: 'bg-level-2-muda',
    ring: 'border-level-2',
    hex: '#f2c230',
  },
  3: {
    fill: 'bg-level-3 text-level-3-teks',
    soft: 'bg-level-3-muda',
    ring: 'border-level-3',
    hex: '#ef7d1f',
  },
  4: {
    fill: 'bg-level-4 text-level-4-teks',
    soft: 'bg-level-4-muda',
    ring: 'border-level-4',
    hex: '#c62828',
  },
}

/**
 * Nama tingkat aktivitas baku (Permen ESDM 15/2011), hanya untuk legenda dan tombol saring.
 * Teks level tiap gunung tetap diambil verbatim dari API.
 */
export const LEVEL_NAME: Record<VolcanoLevel | 0, string> = {
  0: 'Belum tersedia',
  1: 'Normal',
  2: 'Waspada',
  3: 'Siaga',
  4: 'Awas',
}

export function isLevel(n: number): n is VolcanoLevel {
  return n === 1 || n === 2 || n === 3 || n === 4
}

/** Urutan daftar gunung: level tertinggi dulu, lalu nama (PRD F02). */
export function byLevelThenName<
  T extends { level: VolcanoLevel | 0; name: string },
>(a: T, b: T) {
  return b.level - a.level || a.name.localeCompare(b.name, 'id')
}
