/**
 * DATA CONTOH untuk pengembangan frontend. Level dan teks di sini BUKAN data MAGMA;
 * halaman selalu menampilkan banner "data contoh" saat mode mock aktif.
 * Koordinat puncak mendekati lokasi sebenarnya supaya peta masuk akal.
 */
import type { VolcanoLevel, VolcanoSummary } from '../../types'

const LEVEL_TEXT: Record<VolcanoLevel, string> = {
  1: 'Level I (Normal)',
  2: 'Level II (Waspada)',
  3: 'Level III (Siaga)',
  4: 'Level IV (Awas)',
}

type Row = [code: string, name: string, lat: number, lng: number, province: string, level: VolcanoLevel, since: string]

const ROWS: Row[] = [
  ['MER', 'Merapi', -7.5407, 110.4457, 'Jawa Tengah, DI Yogyakarta', 3, '2020-11-05'],
  ['LWK', 'Lewotobi Laki-laki', -8.542, 122.775, 'Nusa Tenggara Timur', 3, '2026-10-21'],
  ['SMR', 'Semeru', -8.1077, 112.922, 'Jawa Timur', 2, '2026-06-14'],
  ['IBU', 'Ibu', 1.488, 127.63, 'Maluku Utara', 2, '2026-03-02'],
  ['LEW', 'Ili Lewotolok', -8.272, 123.505, 'Nusa Tenggara Timur', 2, '2025-12-09'],
  ['KRA', 'Anak Krakatau', -6.102, 105.423, 'Lampung', 2, '2026-01-18'],
  ['MAR', 'Marapi', -0.381, 100.473, 'Sumatera Barat', 2, '2026-08-27'],
  ['DUK', 'Dukono', 1.693, 127.894, 'Maluku Utara', 2, '2025-07-30'],
  ['KAR', 'Karangetang', 2.781, 125.407, 'Sulawesi Utara', 2, '2026-04-11'],
  ['RUA', 'Ruang', 2.3, 125.37, 'Sulawesi Utara', 2, '2026-05-23'],
  ['LOK', 'Lokon', 1.358, 124.792, 'Sulawesi Utara', 2, '2026-09-04'],
  ['SIN', 'Sinabung', 3.17, 98.392, 'Sumatera Utara', 1, '2026-02-15'],
  ['KER', 'Kerinci', -1.697, 101.264, 'Jambi', 1, '2026-07-01'],
  ['DEM', 'Dempo', -4.03, 103.13, 'Sumatera Selatan', 1, '2026-05-10'],
  ['TGK', 'Tangkuban Parahu', -6.77, 107.6, 'Jawa Barat', 1, '2026-04-03'],
  ['SLA', 'Slamet', -7.242, 109.208, 'Jawa Tengah', 1, '2026-06-30'],
  ['BRO', 'Bromo', -7.942, 112.95, 'Jawa Timur', 1, '2026-08-08'],
  ['KLD', 'Kelud', -7.93, 112.308, 'Jawa Timur', 1, '2026-01-27'],
  ['RAU', 'Raung', -8.125, 114.042, 'Jawa Timur', 1, '2026-03-21'],
  ['IJE', 'Ijen', -8.058, 114.242, 'Jawa Timur', 1, '2026-09-19'],
  ['AGU', 'Agung', -8.343, 115.508, 'Bali', 1, '2026-02-08'],
  ['BAT', 'Batur', -8.242, 115.375, 'Bali', 1, '2026-06-06'],
  ['GML', 'Gamalama', 0.81, 127.325, 'Maluku Utara', 1, '2026-07-14'],
  ['BAN', 'Banda Api', -4.525, 129.871, 'Maluku', 1, '2026-05-29'],
]

export const VOLCANOES: VolcanoSummary[] = ROWS.map(([code, name, lat, lng, province, level, since]) => ({
  code,
  name,
  lat,
  lng,
  province,
  level,
  level_text: LEVEL_TEXT[level],
  status_since: `${since}T00:00:00Z`,
}))

export const MERAPI = VOLCANOES[0]

/** Rekomendasi contoh per gunung; gaya kalimat meniru laporan, isinya contoh. */
export const RECOMMENDATIONS: Record<string, { radius_km: number; text: string; visual: string; seismic: string }> = {
  MER: {
    radius_km: 5,
    visual:
      'Cuaca cerah hingga berawan. Asap kawah bertekanan lemah teramati berwarna putih, intensitas tipis, tinggi 25 m di atas puncak. Teramati 9 kali guguran lava ke arah barat daya dengan jarak luncur maksimal 1.800 m.',
    seismic: 'Guguran 112 kali, hembusan 4 kali, hybrid/fase banyak 9 kali, vulkanik dangkal 1 kali.',
    text:
      'Masyarakat agar tidak melakukan kegiatan apa pun di daerah potensi bahaya dalam radius 5 km dari puncak Gunung Merapi. Apabila terjadi perubahan aktivitas yang signifikan, maka status aktivitas Gunung Merapi akan segera ditinjau kembali. Masyarakat agar mewaspadai bahaya lahar dan awan panas guguran terutama saat terjadi hujan di seputar Gunung Merapi.',
  },
  LWK: {
    radius_km: 6,
    visual: 'Gunung api tertutup kabut. Asap kawah utama tidak teramati.',
    seismic: 'Hembusan 3 kali, vulkanik dalam 2 kali, tektonik jauh 5 kali.',
    text:
      'Masyarakat di sekitar G. Lewotobi Laki-laki dan pengunjung/wisatawan tidak melakukan aktivitas apa pun dalam radius 6 km dari pusat erupsi G. Lewotobi Laki-laki. Masyarakat agar tenang dan mengikuti arahan Pemerintah Daerah serta tidak mempercayai isu-isu yang tidak jelas sumbernya.',
  },
  SMR: {
    radius_km: 3,
    visual: 'Gunung api terlihat jelas hingga tertutup kabut. Asap kawah utama berwarna putih dengan intensitas tipis tinggi sekitar 200 m dari puncak.',
    seismic: 'Letusan/erupsi 41 kali, guguran 2 kali, hembusan 6 kali.',
    text:
      'Tidak melakukan aktivitas apa pun di sektor tenggara di sepanjang Besuk Kobokan, sejauh 8 km dari puncak. Di luar jarak tersebut, masyarakat tidak melakukan aktivitas pada jarak 500 m dari tepi sungai di sepanjang Besuk Kobokan. Tidak beraktivitas dalam radius 3 km dari kawah/puncak Gunung Api Semeru.',
  },
}

export function recommendationFor(code: string, name: string, level: VolcanoLevel | 0) {
  const known = RECOMMENDATIONS[code]
  if (known) return known
  const radius = level >= 2 ? (level === 2 ? 2 : 4) : 0
  return {
    radius_km: radius,
    visual: 'Gunung api terlihat jelas. Asap kawah tidak teramati.',
    seismic: 'Tektonik jauh 3 kali.',
    text:
      level >= 2
        ? `Masyarakat di sekitar G. ${name} dan pengunjung/wisatawan agar tidak memasuki kawasan dalam radius ${radius} km dari kawah aktif.`
        : `Masyarakat di sekitar G. ${name} dan pengunjung/wisatawan agar tidak mendekati kawah dan tetap mengikuti arahan pemerintah daerah.`,
  }
}
