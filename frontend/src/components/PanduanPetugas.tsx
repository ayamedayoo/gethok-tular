import { ChevronRight, CircleHelp } from 'lucide-react'
import { useEffect, useMemo } from 'react'
import { Link } from 'react-router'
import { useAuth } from '../auth/context'
import { NAV } from '../layouts/opsNav'
import { mulaiTur, sudahTur, type LangkahTur } from '../lib/tur'
import { Tur } from './Tur'

type Langkah = { to: string; judul: string; isi: string }

/** Urutan kerja petugas dari persiapan sampai pemulihan. */
const ALUR: { fase: string; langkah: Langkah[] }[] = [
  {
    fase: 'Sebelum bencana',
    langkah: [
      { to: '/ops/zona', judul: 'Periksa zona bahaya', isi: 'Pastikan zona kerja desa sesuai peta KRB resmi.' },
      { to: '/ops/kanal', judul: 'Daftarkan warga ke SMS/WA', isi: 'Warga tanpa internet tetap menerima kabar.' },
      { to: '/ops/gladi', judul: 'Latihan gladi digital', isi: 'Uji waktu evakuasi dan temukan hambatan sebelum kejadian.' },
    ],
  },
  {
    fase: 'Saat status naik',
    langkah: [
      { to: '/ops', judul: 'Pantau ringkasan wilayah', isi: 'Kabar 24 jam, pengungsi, warga rentan, kentongan online.' },
      { to: '/ops/kentongan', judul: 'Bunyikan kentongan digital', isi: 'Kirim tanda ke node kentongan di dusun.' },
      { to: '/ops/absen', judul: 'Absen evakuasi', isi: 'Tandai rumah yang sudah kosong dan yang belum.' },
      { to: '/ops/jemput', judul: 'Jemput warga rentan', isi: 'Urutan jemput lansia, difabel, ibu hamil, dan anak.' },
      { to: '/ops/jalan', judul: 'Tandai jalan putus', isi: 'Rute warga otomatis menghindari jalan ini.' },
    ],
  },
  {
    fase: 'Di pengungsian',
    langkah: [
      { to: '/ops/posko', judul: 'Catat pengungsi di posko', isi: 'Keluarga bisa mencari anggota yang sudah tiba.' },
      { to: '/ops/logistik', judul: 'Atur logistik', isi: 'Kebutuhan tiap barak berdasarkan jumlah pengungsi.' },
    ],
  },
  {
    fase: 'Pemulihan dan analisis',
    langkah: [
      { to: '/ops/kerusakan', judul: 'Laporkan kerusakan', isi: 'Foto dan lokasi rumah atau fasilitas yang rusak.' },
      { to: '/ops/sains', judul: 'Baca estimasi sains', isi: 'Abu, lahar, guncangan, helicorder, SAR. Semua berlabel ESTIMASI.' },
      { to: '/ops/simulasi', judul: 'Mode simulasi', isi: 'Latihan dengan kejadian buatan, tanpa mengirim ke warga.' },
    ],
  },
]

function useAlurPeran() {
  const { can } = useAuth()
  return useMemo(
    () =>
      ALUR.map((f) => ({
        ...f,
        langkah: f.langkah.filter((l) => {
          const n = NAV.find((x) => x.to === l.to)
          return n ? can(...n.roles) : false
        }),
      })).filter((f) => f.langkah.length > 0),
    [can],
  )
}

/** Tur petugas: menyorot menu sesuai urutan kerja dan hak akses peran. */
export function TurPetugas({ otomatis, items }: { otomatis: boolean; items: string[] }) {
  const alur = useAlurPeran()
  const langkah: LangkahTur[] = useMemo(() => {
    const out: LangkahTur[] = [
      {
        judul: 'Panduan petugas',
        isi: 'Menu petugas disusun untuk satu alur kerja: persiapan, saat status naik, di pengungsian, lalu pemulihan. Tur ini menunjukkan urutannya.',
      },
    ]
    let no = 1
    for (const f of alur) {
      for (const l of f.langkah) {
        if (!items.includes(l.to)) continue
        out.push({
          target: `ops-${l.to.split('/').pop()}`,
          judul: `${no++}. ${l.judul}`,
          isi: `${f.fase}: ${l.isi}`,
        })
      }
    }
    out.push({
      judul: 'Siap bertugas',
      isi: 'Ulangi panduan ini kapan saja lewat tombol Panduan. Setiap data menampilkan sumber MAGMA Indonesia, PVMBG dan waktu pembaruannya.',
    })
    return out
  }, [alur, items])

  useEffect(() => {
    if (!otomatis || sudahTur('petugas')) return
    const t = setTimeout(() => mulaiTur('petugas'), 900)
    return () => clearTimeout(t)
  }, [otomatis])

  return <Tur nama="petugas" langkah={langkah} />
}

/** Kartu alur kerja di Ringkasan: langkah bernomor sesuai peran. */
export function AlurKerja() {
  const alur = useAlurPeran()
  const awal = alur.map((_, k) => alur.slice(0, k).reduce((n, f) => n + f.langkah.length, 0))
  return (
    <section className="mb-5 rounded-[18px] border border-garis bg-kertas p-4" aria-labelledby="alur-judul">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="alur-judul" className="text-[17px] font-extrabold text-navy">
          Alur kerja petugas
        </h2>
        <button
          type="button"
          onClick={() => mulaiTur('petugas')}
          className="inline-flex min-h-11 items-center gap-1.5 rounded-kontrol px-3 text-[14px] font-bold text-navy hover:bg-abu"
        >
          <CircleHelp className="size-4" aria-hidden="true" />
          Mulai tur
        </button>
      </div>
      <details className="workflow-details">
        <summary>Lihat urutan kerja <span>{alur.reduce((n, f) => n + f.langkah.length, 0)} langkah</span><ChevronRight aria-hidden="true" /></summary>
        <div className="mt-2 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {alur.map((f, k) => (
          <div key={f.fase}>
            <p className="text-[12px] font-bold tracking-wide text-teal-tua uppercase">{f.fase}</p>
            <ol className="mt-1 grid gap-1">
              {f.langkah.map((l, j) => {
                const no = awal[k] + j + 1
                return (
                  <li key={l.to}>
                    <Link
                      to={l.to}
                      className="flex min-h-11 items-start gap-2 rounded-kontrol px-2 py-1.5 hover:bg-abu"
                    >
                      <span className="mt-0.5 inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-navy text-[12px] font-bold text-kertas">
                        {no}
                      </span>
                      <span className="min-w-0">
                        <span className="block text-[14px] font-bold text-navy">{l.judul}</span>
                        <span className="block text-[13px] leading-snug text-batu">{l.isi}</span>
                      </span>
                      <ChevronRight className="mt-1 ml-auto size-4 shrink-0 text-batu" aria-hidden="true" />
                    </Link>
                  </li>
                )
              })}
            </ol>
          </div>
        ))}
        </div>
      </details>
    </section>
  )
}
