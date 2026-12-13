import { ChevronRight, Compass, PlayCircle, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { mulaiTur, sudahTur, type LangkahTur } from '../lib/tur'
import { Tur } from './Tur'

const BASE = import.meta.env.BASE_URL
const VIDEO_DEMO = `${BASE}demo/tutorial-gethok-tular.mp4`

/** Urutan tur warga. Target = atribut data-tur di halaman. */
const TUR_WARGA: LangkahTur[] = [
  {
    judul: 'Selamat datang di Gethok Tular',
    isi: 'Gethok Tular membantu warga lereng gunung api tahu status gunung, wilayahnya aman atau tidak, dan ke mana harus mengungsi. Tur ini hanya 1 menit. Tekan Lanjut.',
    rute: '/',
  },
  {
    target: 'level',
    judul: '1. Lihat status gunung api',
    isi: 'Kartu warna menunjukkan berapa gunung di tiap level: hijau Normal, kuning Waspada, oranye Siaga, merah Awas. Ketuk salah satu untuk menyaring daftar.',
    rute: '/',
  },
  {
    target: 'peta',
    judul: 'Peta gunung api',
    isi: 'Segitiga berwarna adalah gunung api. Ketuk segitiga untuk membuka laporan lengkap dari MAGMA Indonesia, PVMBG.',
    rute: '/',
  },
  {
    target: 'kabar',
    judul: '2. Baca kabar terbaru',
    isi: 'Kabar gunung api, gempa dan tsunami, serta gerakan tanah dikumpulkan di sini, lengkap dengan sumber dan waktu terbitnya.',
    rute: '/',
  },
  {
    target: 'cek-lokasi',
    judul: '3. Cek lokasi Anda',
    isi: 'Ketuk untuk tahu apakah rumah Anda masuk kawasan rawan bencana. Lokasi dibulatkan sekitar 100 meter dan tidak disimpan.',
    rute: '/',
  },
  {
    target: 'nav-rute',
    judul: '4. Rute evakuasi',
    isi: 'Menu Rute menunjukkan jalan tercepat ke barak pengungsian terdekat, menghindari zona bahaya dan jalan yang dilaporkan putus.',
  },
  {
    target: 'nav-langganan',
    judul: '5. Langganan kabar',
    isi: 'Dapatkan kabar lewat notifikasi HP, SMS, atau WhatsApp. Tanpa internet? Kirim SMS "DAFTAR" ke nomor desa.',
  },
  {
    target: 'bantuan',
    judul: '6. Saat darurat',
    isi: 'Di bagian bawah ada alat penting: cek keaslian pesan berantai, cari keluarga di pengungsian, dengar kentongan digital, dan pengaturan aksesibilitas.',
  },
  {
    target: 'masuk',
    judul: 'Untuk petugas',
    isi: 'Petugas BPBD, perangkat desa, dan posko masuk lewat tombol ini. Warga tidak perlu akun. Anda bisa mengulang tur dari tombol Panduan kapan saja.',
  },
]

/** Pasang tur warga dan buka otomatis pada kunjungan pertama. */
export function TurWarga({ otomatis }: { otomatis: boolean }) {
  useEffect(() => {
    if (!otomatis || sudahTur('warga')) return
    const t = setTimeout(() => mulaiTur('warga'), 900)
    return () => clearTimeout(t)
  }, [otomatis])
  return <Tur nama="warga" langkah={TUR_WARGA} />
}

const LANGKAH = [
  { to: '/', judul: 'Lihat status gunung api', isi: 'Warna kartu = level. Ketuk gunung di peta untuk laporan lengkap.' },
  { to: '/lokasi', judul: 'Cek lokasi Anda', isi: 'Tahu apakah rumah masuk kawasan rawan bencana.' },
  { to: '/rute', judul: 'Siapkan rute evakuasi', isi: 'Jalan tercepat ke barak terdekat, menghindari zona bahaya.' },
  { to: '/langganan', judul: 'Langganan kabar', isi: 'Notifikasi HP, SMS, atau WhatsApp. Bisa tanpa internet.' },
  { to: '/cek', judul: 'Cek pesan berantai', isi: 'Pastikan pesan yang beredar asli sebelum disebarkan.' },
  { to: '/keluarga', judul: 'Cari keluarga', isi: 'Saat mengungsi, cari tahu anggota keluarga ada di barak mana.' },
  { to: '/belajar', judul: 'Belajar siaga', isi: 'Arti tiap level, isi tas siaga, dan kuis singkat.' },
]

export function PanduanBeranda() {
  const [buka, setBuka] = useState(false)
  const [video, setVideo] = useState(false)
  return (
    <section className="panduan mb-6" aria-labelledby="panduan-judul" data-tur="panduan">
      <div
        className="panduan-kepala foto"
        style={{ backgroundImage: `url(${BASE}visual/merapi-raden-saleh-1865.jpg)` }}
      >
        <span className="panduan-kredit">
          Raden Saleh, <i>Merapi</i> (1865) ·{' '}
          <a href="https://commons.wikimedia.org/wiki/File:Raden_Saleh_-_Merapi,_Eruption_by_Night_(1865).jpg">
            domain publik
          </a>
        </span>
        <h2 id="panduan-judul" className="text-[22px] leading-tight font-extrabold">
          Baru pertama kali di sini?
        </h2>
        <p className="mt-1 text-[15px] leading-relaxed text-kertas/90">
          Pantau gunung api, cek keamanan rumah, dan siapkan jalur mengungsi. Gratis, tanpa akun.
        </p>
        <div className="panduan-aksi">
          <button type="button" className="utama" onClick={() => mulaiTur('warga')}>
            <Compass className="size-5" aria-hidden="true" />
            Mulai tur 1 menit
          </button>
          <button type="button" className="kedua" onClick={() => setVideo(true)}>
            <PlayCircle className="size-5" aria-hidden="true" />
            Tonton video demo
          </button>
        </div>
      </div>
      <button
        type="button"
        aria-expanded={buka}
        aria-controls="panduan-langkah"
        onClick={() => setBuka(!buka)}
        className="flex min-h-[52px] w-full items-center justify-between px-4 text-left text-[15px] font-bold text-navy hover:bg-abu"
      >
        Cara memakai, langkah demi langkah
        <ChevronRight
          className={`size-5 transition-transform ${buka ? 'rotate-90' : ''}`}
          aria-hidden="true"
        />
      </button>
      {buka && (
        <ol id="panduan-langkah" className="panduan-langkah">
          {LANGKAH.map((l) => (
            <li key={l.to}>
              <Link to={l.to}>
                <span>
                  <strong>{l.judul}</strong>
                  <small>{l.isi}</small>
                </span>
                <ChevronRight className="size-4 text-batu" aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ol>
      )}
      {video && <VideoDemo onClose={() => setVideo(false)} />}
    </section>
  )
}

export function VideoDemo({ onClose }: { onClose: () => void }) {
  const tutup = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    tutup.current?.focus()
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  return (
    <div
      className="video-demo"
      role="dialog"
      aria-modal="true"
      aria-label="Video demo cara memakai Gethok Tular"
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="video-demo-kotak">
        <div className="flex items-center justify-between bg-navy px-3 py-1.5 text-kertas">
          <p className="text-[14px] font-bold">Video demo · cara memakai Gethok Tular</p>
          <button
            ref={tutup}
            type="button"
            onClick={onClose}
            aria-label="Tutup video"
            className="inline-flex size-11 items-center justify-center rounded-full hover:bg-kertas/10"
          >
            <X className="size-5" aria-hidden="true" />
          </button>
        </div>
        <video controls autoPlay playsInline preload="metadata" src={VIDEO_DEMO}>
          <track kind="captions" srcLang="id" label="Indonesia" src={`${BASE}demo/tutorial-gethok-tular.vtt`} default />
        </video>
      </div>
    </div>
  )
}
