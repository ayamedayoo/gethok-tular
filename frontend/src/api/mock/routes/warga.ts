import { MERAPI } from '../data/volcanoes'
import { DEMO_TIME, RECOMMENDATION, SHELTERS } from '../data/evacuation'
import { fail, ok } from '../http'
import type { MockRoute } from '../router'
import { getState } from '../store'

const NAMA: Record<string, string> = { '3404170': 'Cangkringan', '3404160': 'Pakem', '3404110': 'Ngemplak' }
const DISCLAIMER =
  'Sumber: MAGMA Indonesia, PVMBG. Bukan kanal peringatan resmi PVMBG. Ikuti arahan BPBD dan perangkat desa.'

/** Papan videotron, langganan wisatawan, dan info kanal SMS/WA untuk demo tanpa backend. */
export const wargaRoutes: MockRoute[] = [
  {
    method: 'GET',
    path: '/api/public/papan/:region',
    handler: ({ params }) => {
      if (!/^\d{7}$/.test(params.region)) return fail(422, 'validation', 'Kode kecamatan 7 digit')
      const sim = getState().simulation.enabled
      return ok(
        {
          wilayah: { id: params.region, nama: NAMA[params.region] ?? 'Contoh' },
          kabar: [
            {
              id: 'demo-var',
              judul: `[Gunung Merapi] Laporan Aktivitas ${sim ? '12/12 09:12' : '13/12 06:00'} WIB`,
              ringkas: sim ? RECOMMENDATION : 'Potensi bahaya berupa guguran lava dan awan panas guguran pada sektor selatan-barat daya. Masyarakat agar tidak melakukan kegiatan apa pun di daerah potensi bahaya.',
              kode_cek: 'A1F3C2D4',
              gunung: 'MER',
              waktu: DEMO_TIME,
            },
          ],
          gunung: [{ kode: MERAPI.code, nama: MERAPI.name, level: MERAPI.level || null,
            status: MERAPI.level_text, sejak: MERAPI.status_since }],
          pengungsian: SHELTERS.map((s) => ({ nama: s.name, kapasitas: s.capacity, titik_kumpul: false })),
          langganan: { sms: null, wa: null, ketik: `DAFTAR ${(NAMA[params.region] ?? 'CANGKRINGAN').toUpperCase()}` },
          disclaimer: DISCLAIMER,
        },
        { sourceUpdatedAt: DEMO_TIME, simulated: sim },
      )
    },
  },
  {
    method: 'GET',
    path: '/api/public/wisata/:code',
    handler: ({ params }) => {
      const code = params.code.toUpperCase()
      if (!/^[A-Z]{3,4}$/.test(code)) return fail(422, 'validation', 'Kode gunung 3-4 huruf')
      return ok(
        {
          gunung: code,
          topic: `gt-kec-g-${code.toLowerCase()}`,
          ntfy_url: `https://ntfy.sh/gt-kec-g-${code.toLowerCase()}`,
          qr_png: '',
          sms: { nomor: null, ketik: `DAFTAR GUNUNG ${code}` },
          petunjuk: [
            'Pindai QR di basecamp, loket tiket, atau jip wisata.',
            'Tanpa akun, tanpa data pribadi. Berhenti kapan saja dari aplikasi ntfy.',
            'Tidak punya internet? Kirim SMS DAFTAR GUNUNG ke nomor gerbang desa.',
          ],
        },
        { disaster: false },
      )
    },
  },
]
