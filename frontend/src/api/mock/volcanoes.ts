import type { VolcanoLevel, VolcanoSummary } from '../types'
import { LEVEL_NAME, ROMAWI } from '../../lib/levels'

type DemoVolcano = [code: string, name: string, province: string, lat: number, lng: number, level: VolcanoLevel, since: string]

// Cuplikan untuk demo. Level dan rekomendasi di mode ini adalah contoh.
const rows: DemoVolcano[] = [
  ['AGU', 'Agung', 'Bali', -8.342, 115.508, 1, '2026-07-14'],
  ['KRA', 'Anak Krakatau', 'Lampung', -6.102, 105.423, 2, '2026-07-15'],
  ['AWU', 'Awu', 'Sulawesi Utara', 3.682846, 125.45598, 2, '2026-07-14'],
  ['BAN', 'Banda Api', 'Maluku', -4.523, 129.881, 1, '2026-07-14'],
  ['BAT', 'Batur', 'Bali', -8.242, 115.375, 1, '2026-07-14'],
  ['DEM', 'Dempo', 'Sumatera Selatan', -4.03, 103.13, 1, '2026-07-14'],
  ['IBU', 'Ibu', 'Maluku Utara', 1.488, 127.63, 2, '2026-07-03'],
  ['LEW', 'Ili Lewotolok', 'Nusa Tenggara Timur', -8.272, 123.505, 2, '2026-07-14'],
  ['KAR', 'Karangetang', 'Sulawesi Utara', 2.78, 125.406, 2, '2026-07-14'],
  ['KLD', 'Kelud', 'Jawa Timur', -7.93, 112.308, 1, '2026-07-14'],
  ['KER', 'Kerinci', 'Jambi, Sumatera Barat', -1.697, 101.264, 1, '2026-07-14'],
  ['LAM', 'Lamongan', 'Jawa Timur', -7.979, 113.342, 1, '2026-07-14'],
  ['LWK', 'Lewotobi Laki-laki', 'Nusa Tenggara Timur', -8.5389, 122.7682, 3, '2026-07-15'],
  ['LOK', 'Lokon', 'Sulawesi Utara', 1.358, 124.792, 2, '2026-07-14'],
  ['MAH', 'Mahawu', 'Sulawesi Utara', 1.352, 124.865, 1, '2026-07-14'],
  ['MAR', 'Marapi', 'Sumatera Barat', -0.381, 100.473, 2, '2026-07-14'],
  ['MER', 'Merapi', 'Daerah Istimewa Yogyakarta dan Jawa Tengah', -7.542, 110.442, 3, '2026-07-15'],
  ['RIN', 'Rinjani', 'Nusa Tenggara Barat', -8.42, 116.47, 1, '2026-07-14'],
  ['SMR', 'Semeru', 'Jawa Timur', -8.108, 112.92, 2, '2026-07-15'],
  ['SIN', 'Sinabung', 'Sumatera Utara', 3.17, 98.392, 1, '2026-07-14'],
  ['SOP', 'Soputan', 'Sulawesi Utara', 1.1145, 124.737, 2, '2026-07-14'],
  ['TAL', 'Talang', 'Sumatera Barat', -0.978, 100.679, 1, '2026-07-14'],
  ['TPR', 'Tangkuban Parahu', 'Jawa Barat', -6.77, 107.6, 1, '2026-07-14'],
  ['WUR', 'Wurlali', 'Maluku', -7.125, 128.675, 1, '2026-07-14'],
]

export const VOLCANOES: (VolcanoSummary & { level: VolcanoLevel })[] = rows.map(
  ([code, name, province, lat, lng, level, status_since]) => ({
    code, name, province, lat, lng, level, status_since,
    level_text: `Level ${ROMAWI[level]} (${LEVEL_NAME[level]})`,
  }),
)

export function recommendationFor(code: string, name: string, level: VolcanoLevel) {
  const radius_km = ({ MER: 5, LWK: 6, SMR: 5 } as Record<string, number>)[code] ?? 0
  return {
    radius_km,
    text: radius_km
      ? `Contoh laporan latihan. Warga dan pengunjung menghindari area dalam radius ${radius_km} km dari puncak ${name}.`
      : 'Contoh laporan latihan. Warga dan pengunjung mengikuti arahan petugas setempat.',
    visual: level > 1 ? 'Contoh pengamatan. Asap kawah terlihat dari pos pengamatan.' : null,
    seismic: null,
  }
}
