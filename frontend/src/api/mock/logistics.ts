import type { LogisticsNeeds } from '../types'
import { getState } from './store'

// Rasio contoh sama dengan backend/config/logistik.yaml; angka live selalu dihitung server.
const CONFIG = [
  ['air_minum', 'Air minum', 'liter', 'semua', 2.5, false],
  ['beras', 'Beras', 'kg', 'semua', 0.4, false],
  ['selimut', 'Selimut / tikar', 'lembar', 'semua', 1, true],
  ['popok', 'Popok bayi', 'buah', 'balita', 6, false],
  ['susu_formula', 'Susu/MP-ASI', 'paket', 'balita', 1, false],
  ['obat_lansia', 'Paket obat rutin lansia', 'paket', 'lansia', 1, true],
  ['pembalut_ibu_hamil', 'Paket kesehatan ibu hamil', 'paket', 'ibu_hamil', 1, true],
  ['kursi_roda', 'Alat bantu mobilitas', 'unit', 'disabilitas', 1, true],
] as const

export function mockLogistics(days: number, shelterId: string | null): LogisticsNeeds {
  const state = getState()
  return {
    label: 'Perkiraan kebutuhan berdasarkan rasio standar yang dapat diubah BPBD.', days,
    shelters: state.operations.shelters.filter((s) => !shelterId || s.id === shelterId).map((s) => {
      const active = state.operations.checkins.filter((c) => c.shelter_id === s.id && !c.checked_out_at)
      const composition = Object.fromEntries(['balita', 'lansia', 'ibu_hamil', 'disabilitas'].map((key) => [key, active.reduce((n, c) => n + (c.composition[key as keyof typeof c.composition] ?? 0), 0)]))
      return { shelter_id: s.id, shelter: s.name, people: s.occupied, composition, vona_active: false,
        items: CONFIG.map(([key, nama, satuan, per, ratio, once]) => {
          const count = per === 'semua' ? s.occupied : composition[per] ?? 0
          const qty = count * ratio * (once ? 1 : days)
          return { key, nama, satuan, jumlah: satuan === 'liter' || satuan === 'kg' ? Math.round(qty * 10) / 10 : Math.ceil(qty),
            dasar: `${count} ${per} × ${ratio} ${satuan}${once ? '' : '/hari'}`, alasan: null }
        }),
      }
    }),
  }
}
