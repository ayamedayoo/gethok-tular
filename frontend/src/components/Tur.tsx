import { ArrowLeft, ArrowRight, X } from 'lucide-react'
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { EVENT_TUR, tandaiTur, type LangkahTur } from '../lib/tur'

/**
 * Tur interaktif: menyorot bagian layar satu per satu dengan penjelasan singkat.
 *
 * Langkah menunjuk elemen lewat atribut `data-tur="..."`. Bila elemen tak terlihat
 * (mis. menu bawah di layar lebar), kartu tampil di tengah. Langkah boleh membawa
 * `rute` agar tur berpindah halaman sebelum menyorot.
 * Aksesibel: dialog modal, fokus pindah ke kartu, Esc menutup, panah kiri/kanan berpindah.
 */
function cariTarget(sel?: string): HTMLElement | null {
  if (!sel) return null
  const semua = document.querySelectorAll<HTMLElement>(`[data-tur="${sel}"]`)
  for (const el of semua) {
    const r = el.getBoundingClientRect()
    if (r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden') return el
  }
  return null
}

type Kotak = { top: number; left: number; width: number; height: number }

export function Tur({ nama, langkah }: { nama: string; langkah: LangkahTur[] }) {
  const [aktif, setAktif] = useState(false)
  const [i, setI] = useState(0)
  const [kotak, setKotak] = useState<Kotak | null>(null)
  const kartu = useRef<HTMLDivElement>(null)
  const kembaliKe = useRef<HTMLElement | null>(null)
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const s = langkah[i]

  useEffect(() => {
    const on = (e: Event) => {
      if ((e as CustomEvent).detail !== nama) return
      kembaliKe.current = document.activeElement as HTMLElement | null
      setI(0)
      setAktif(true)
    }
    window.addEventListener(EVENT_TUR, on)
    return () => window.removeEventListener(EVENT_TUR, on)
  }, [nama])

  const tutup = useCallback(() => {
    tandaiTur(nama)
    setAktif(false)
    setKotak(null)
    kembaliKe.current?.focus?.()
  }, [nama])

  // pindah halaman bila langkah memintanya
  useEffect(() => {
    if (aktif && s?.rute && s.rute !== pathname) navigate(s.rute)
  }, [aktif, s, pathname, navigate])

  // Gulir target ke tengah sekali per langkah, lalu ukur tiap frame selama tur aktif:
  // tata letak bisa bergeser tanpa peristiwa gulir (peta selesai dimuat, gambar masuk).
  useLayoutEffect(() => {
    if (!aktif || !s) return
    let batal = false
    let raf = 0
    let sudahGulir = false
    let lalu = '\u0000'
    const kurang = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const ukur = () => {
      if (batal) return
      const el = cariTarget(s.target)
      if (el && !sudahGulir) {
        sudahGulir = true
        // menu geser horizontal (ponsel) ikut digulir ke tengah; gulir halus bertingkat sering batal
        el.scrollIntoView({ block: 'center', inline: 'center', behavior: kurang || el.closest('nav') ? 'auto' : 'smooth' })
      }
      const r = el?.getBoundingClientRect()
      const kunciBaru = r ? `${r.top}|${r.left}|${r.width}|${r.height}` : ''
      if (kunciBaru !== lalu) {
        lalu = kunciBaru
        setKotak(r ? { top: r.top, left: r.left, width: r.width, height: r.height } : null)
      }
      raf = requestAnimationFrame(ukur)
    }
    ukur()
    return () => {
      batal = true
      cancelAnimationFrame(raf)
    }
  }, [aktif, s, pathname])

  // tinggi kartu sebenarnya untuk menempatkan kartu tanpa menutupi target
  const [tinggiKartu, setTinggiKartu] = useState(240)
  useLayoutEffect(() => {
    const h = kartu.current?.offsetHeight
    if (h && Math.abs(h - tinggiKartu) > 1) setTinggiKartu(h)
  }, [aktif, i, tinggiKartu])

  useEffect(() => {
    if (aktif) kartu.current?.focus()
  }, [aktif, i])

  if (!aktif || !s) return null

  const terakhir = i === langkah.length - 1
  const lanjut = () => (terakhir ? tutup() : setI(i + 1))
  const mundur = () => i > 0 && setI(i - 1)

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') tutup()
    else if (e.key === 'ArrowRight') lanjut()
    else if (e.key === 'ArrowLeft') mundur()
    else if (e.key === 'Tab') {
      // jebak fokus di dalam kartu
      const f = kartu.current?.querySelectorAll<HTMLElement>('button')
      if (!f?.length) return
      const first = f[0]
      const last = f[f.length - 1]
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      }
    }
  }

  const pad = 8
  const vw = window.innerWidth
  const vh = window.innerHeight
  const lebarKartu = Math.min(360, vw - 24)
  let gayaKartu: React.CSSProperties
  if (kotak) {
    const jarak = pad + 12
    const left = Math.max(12, Math.min(vw - lebarKartu - 12, kotak.left + kotak.width / 2 - lebarKartu / 2))
    const ruangBawah = vh - (kotak.top + kotak.height + jarak)
    const ruangAtas = kotak.top - jarak
    let top: number
    if (ruangBawah >= tinggiKartu + 12) top = kotak.top + kotak.height + jarak
    else if (ruangAtas >= tinggiKartu + 12) top = ruangAtas - tinggiKartu
    // target terlalu besar: letakkan kartu di sisi layar yang lebih lapang
    else top = ruangBawah >= ruangAtas ? vh - tinggiKartu - 12 : 12
    gayaKartu = { top: Math.max(12, Math.min(top, vh - tinggiKartu - 12)), left, width: lebarKartu }
  } else {
    gayaKartu = { top: '50%', left: '50%', width: lebarKartu, transform: 'translate(-50%, -50%)' }
  }

  return (
    <div className="tur" onKeyDown={onKey}>
      <svg className="tur-latar" aria-hidden="true" width="100%" height="100%">
        <defs>
          <mask id="tur-lubang">
            <rect width="100%" height="100%" fill="white" />
            {kotak && (
              <rect
                x={kotak.left - pad}
                y={kotak.top - pad}
                width={kotak.width + pad * 2}
                height={kotak.height + pad * 2}
                rx="14"
                fill="black"
              />
            )}
          </mask>
        </defs>
        <rect width="100%" height="100%" fill="rgb(32 40 53 / 0.62)" mask="url(#tur-lubang)" />
      </svg>
      {kotak && (
        <div
          className="tur-sorot"
          aria-hidden="true"
          style={{
            top: kotak.top - pad,
            left: kotak.left - pad,
            width: kotak.width + pad * 2,
            height: kotak.height + pad * 2,
          }}
        />
      )}
      <div
        ref={kartu}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tur-judul"
        aria-describedby="tur-isi"
        tabIndex={-1}
        className="tur-kartu"
        style={gayaKartu}
      >
        <div className="flex items-start justify-between gap-3">
          <p className="text-[12px] font-bold tracking-wide text-teal-tua uppercase">
            Langkah {i + 1} dari {langkah.length}
          </p>
          <button type="button" onClick={tutup} className="tur-x" aria-label="Tutup tur">
            <X className="size-4" aria-hidden="true" />
          </button>
        </div>
        <h2 id="tur-judul" className="mt-1 text-[19px] leading-snug font-extrabold text-navy">
          {s.judul}
        </h2>
        <p id="tur-isi" aria-live="polite" className="mt-1.5 text-[15px] leading-relaxed text-navy-700">
          {s.isi}
        </p>
        <div className="tur-titik" aria-hidden="true">
          {langkah.map((_, k) => (
            <span key={k} className={k === i ? 'aktif' : ''} />
          ))}
        </div>
        <div className="mt-3 flex items-center gap-2">
          {i === 0 ? (
            <button type="button" onClick={tutup} className="tur-btn-2">
              Lewati
            </button>
          ) : (
            <button type="button" onClick={mundur} className="tur-btn-2">
              <ArrowLeft className="size-4" aria-hidden="true" />
              Kembali
            </button>
          )}
          <button type="button" onClick={lanjut} className="tur-btn ml-auto">
            {terakhir ? 'Selesai' : 'Lanjut'}
            {!terakhir && <ArrowRight className="size-4" aria-hidden="true" />}
          </button>
        </div>
      </div>
    </div>
  )
}
