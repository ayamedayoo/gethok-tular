import type { EdukasiContent, ImpactMetrics } from '../../types'

/**
 * Materi edukasi contoh, isinya sama dengan backend/app/dampak/edukasi.py supaya mode contoh
 * dan server memberi teks yang sama.
 */
export const EDUKASI: EdukasiContent = {
  label: 'Materi belajar, bukan peringatan. Status yang berlaku selalu dari PVMBG.',
  rujukan_status: 'https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas',
  tingkat_aktivitas: [
    {
      level: 1,
      status: 'Normal',
      arti: 'Pengamatan visual dan instrumental tidak menunjukkan peningkatan aktivitas yang berarti.',
      yang_dilakukan: [
        'Beraktivitas seperti biasa dan patuhi larangan di sekitar kawah bila ada.',
        'Kenali jalur evakuasi dan titik kumpul di desa.',
        'Siapkan tas siaga dan simpan nomor penting.',
      ],
    },
    {
      level: 2,
      status: 'Waspada',
      arti: 'Ada peningkatan aktivitas di atas normal yang terpantau lewat pengamatan.',
      yang_dilakukan: [
        'Ikuti kabar resmi PVMBG dan pemerintah daerah.',
        'Jangan masuk ke radius yang dilarang dalam rekomendasi resmi.',
        'Periksa tas siaga dan rencana keluarga.',
      ],
    },
    {
      level: 3,
      status: 'Siaga',
      arti: 'Peningkatan aktivitas makin nyata dan dapat berlanjut ke erupsi.',
      yang_dilakukan: [
        'Patuhi radius dan sektor bahaya dalam rekomendasi resmi.',
        'Siapkan evakuasi, terutama lansia, anak, ibu hamil, dan penyandang disabilitas.',
        'Simak pengumuman desa dan BPBD.',
      ],
    },
    {
      level: 4,
      status: 'Awas',
      arti: 'Erupsi sedang terjadi atau diperkirakan segera terjadi.',
      yang_dilakukan: [
        'Segera evakuasi sesuai perintah BPBD ke tempat pengungsian di luar zona bahaya.',
        'Jangan kembali ke zona bahaya sebelum ada izin petugas.',
        'Gunakan masker dan lindungi mata dari abu.',
      ],
    },
  ],
  tas_siaga: [
    { item: 'Dokumen penting (KTP, KK, ijazah, surat tanah) dalam plastik kedap air', wajib: true },
    { item: 'Air minum dan makanan siap santap untuk ±3 hari', wajib: true },
    { item: 'Obat pribadi dan kotak P3K', wajib: true },
    { item: 'Masker (lebih baik N95) dan kacamata pelindung dari abu', wajib: true },
    { item: 'Senter, baterai cadangan, dan pengisi daya/power bank', wajib: true },
    { item: 'Pakaian ganti, selimut, dan jas hujan', wajib: true },
    { item: 'Uang tunai secukupnya', wajib: true },
    { item: 'Peluit untuk memberi tanda', wajib: false },
    { item: 'Radio kecil bertenaga baterai', wajib: false },
    { item: 'Perlengkapan bayi, lansia, atau penyandang disabilitas bila ada', wajib: false },
    { item: 'Alat mandi dan pembalut', wajib: false },
  ],
  kuis: [
    {
      tanya: 'Siapa yang berwenang menetapkan status gunung api?',
      pilihan: ['PVMBG (Badan Geologi)', 'Aplikasi di HP', 'Kepala desa'],
      jawaban: 0,
      penjelasan: 'Status ditetapkan PVMBG. Gethok Tular hanya meneruskan kabar resmi dari MAGMA.',
    },
    {
      tanya: 'Status naik ke Siaga. Apa langkah pertama?',
      pilihan: ['Menunggu sampai erupsi', 'Patuhi radius bahaya dan siapkan evakuasi', 'Naik melihat kawah'],
      jawaban: 1,
      penjelasan: 'Pada Siaga, patuhi radius dalam rekomendasi resmi dan siapkan evakuasi keluarga.',
    },
    {
      tanya: 'Menerima pesan berantai tentang status gunung. Bagaimana memastikan keasliannya?',
      pilihan: ['Langsung diteruskan', 'Cek di halaman Cek Keaslian atau MAGMA', 'Percaya bila banyak yang kirim'],
      jawaban: 1,
      penjelasan: 'Kabar Gethok Tular bertanda tangan digital dan bisa dicek di halaman /cek.',
    },
  ],
  latihan_rute: {
    endpoint: '/api/public/edukasi/latihan-rute',
    radius_km: { min: 2, max: 15, default: 7 },
    keterangan: 'Coba rute keluar dari zona fiktif di sekitar gunung pilihan Anda.',
  },
}

const REGISTERED = [
  'cap_ven', 'cap_vona', 'cap_vona_latest', 'cities', 'districts', 'eq_detail', 'eq_latest', 'eq_list',
  'gm_detail', 'gm_latest', 'gm_list', 'helicorder_detail', 'helicorder_list', 'home_esdm', 'my_location',
  'press_release', 'press_release_detail', 'provinces', 'rektek', 'statistics', 'var_code', 'var_filter',
  'var_latest', 'var_notice', 'ven_detail', 'ven_filter', 'ven_latest', 'ven_list', 'visual_detail',
  'visual_list', 'volcano_list', 'volcano_status', 'volcano_status_date', 'vona_detail', 'vona_filter',
  'vona_latest', 'vona_list', 'wms', 'wms_layers',
]
const CALLS: Record<string, number> = {
  volcano_status_date: 412, var_latest: 405, eq_latest: 368, gm_latest: 141, vona_latest: 139, ven_latest: 136,
  my_location: 94, volcano_list: 30, var_notice: 22, eq_detail: 12, press_release: 9, provinces: 6,
  cities: 6, districts: 6, gm_detail: 5, vona_detail: 4,
}

/** Angka contoh untuk mode latihan; di server dihitung dari tabel kabar dan pengiriman. */
export function impactSample(simulated: boolean): ImpactMetrics {
  const now = new Date()
  const since = new Date(now.getTime() - 30 * 86400_000)
  return {
    window_days: 30,
    simulated,
    alerts: { total: 46, by_type: { VAR: 24, EQ: 11, GM: 5, VONA: 4, LAPSUS: 2 } },
    detect_lag: { n: 46, median_s: 52, p90_s: 118, max_s: 301 },
    send_lag_by_channel: {
      feed: { n: 46, median_s: 1.2, p90_s: 2.4, max_s: 6.1 },
      mesh: { n: 12, median_s: 18.5, p90_s: 41, max_s: 63 },
      ntfy: { n: 31, median_s: 3.8, p90_s: 7.9, max_s: 15.2 },
      sse: { n: 46, median_s: 0.6, p90_s: 1.1, max_s: 2.3 },
    },
    end_to_end: { n: 31, median_s: 61, p90_s: 134, max_s: 318 },
    kentongan_ack: { sent: 12, acked: 11, rate: 0.917, lag: { n: 11, median_s: 24, p90_s: 52, max_s: 75 } },
    magma_endpoints: {
      registered: REGISTERED.length,
      called: Object.keys(CALLS).length,
      calls: CALLS,
      not_called: REGISTERED.filter((n) => !(n in CALLS)),
    },
    definitions: {
      detect_lag: 'terbit di MAGMA sampai terdeteksi backend Gethok Tular',
      send_lag_by_channel: 'terdeteksi sampai pesan terkirim, per kanal',
      end_to_end: 'terbit di MAGMA sampai pengiriman pertama tercatat berhasil (ntfy atau gateway kentongan); bukan pengukuran penerimaan HP',
      kentongan_ack: 'pesan unik per wilayah tujuan yang dikonfirmasi setidaknya satu node; pengiriman ulang dan ACK berulang dihitung sekali; jeda dari pengiriman pertama',
    },
    computed_at: now.toISOString(),
    since: since.toISOString().slice(0, 10),
  }
}
