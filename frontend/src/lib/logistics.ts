import type { LogisticsNeeds } from '../api/types'

/** Ekspor memakai angka yang sudah dihitung server, termasuk kebutuhan sekali pemberian. */
export function logisticsCsv(data: LogisticsNeeds, simulated: boolean) {
  const cell = (value: unknown) => {
    let s = String(value ?? '')
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s
    return '"' + s.replaceAll('"', '""') + '"'
  }
  return '\uFEFF' + [
    ['Pengungsian', 'Jumlah orang', 'Kebutuhan', 'Jumlah', 'Satuan', 'Dasar', 'Alasan', 'Hari'],
    ...data.shelters.flatMap((s) => s.items.map((it) => [s.shelter, s.people, it.nama, it.jumlah, it.satuan, it.dasar, it.alasan, data.days])),
    [], [data.label], ...(simulated ? [['SIMULASI — BUKAN DATA RESMI']] : []),
  ].map((row) => row.map(cell).join(',')).join('\r\n')
}
