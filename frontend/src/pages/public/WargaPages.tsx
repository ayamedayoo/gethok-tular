import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router'
import { Accessibility, Ear, Mic, MicOff, Mountain, ShieldCheck, Smartphone, Tv } from 'lucide-react'
import { API_MODE, DISCLAIMER, SOURCE_NAME } from '../../api/config'
import { useData } from '../../api/operations'
import type { Attribution } from '../../api/types'
import { SourceBadge } from '../../components/SourceBadge'
import { DataState, Notice, Panel, Screen } from '../../components/Workspace'
import { QrCode } from '../../components/QrCode'
import { DengarDecoder, encode, parsePayload, type KabarDengar } from '../../lib/dengar'
import { POLA_GETAR, beriTahu, readAkses, saveAkses, type AksesSetting } from '../../lib/akses'
import { formatTanggalZona } from '../../lib/time'

/* ---------------- /dengar: Kentongan Suara Digital ---------------- */
type Didengar = KabarDengar & { mentah: string; jam: string }

export function DengarPage() {
  const [aktif, setAktif] = useState(false)
  const [galat, setGalat] = useState('')
  const [hasil, setHasil] = useState<Didengar[]>([])
  const [level, setLevel] = useState(0)
  const stop = useRef<() => void>(() => {})

  useEffect(() => () => stop.current(), [])

  async function mulai() {
    setGalat('')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: true },
      })
      const ctx = new AudioContext()
      const src = ctx.createMediaStreamSource(stream)
      // ScriptProcessor dipakai karena didukung HP lama; audio tidak pernah keluar dari HP.
      const node = ctx.createScriptProcessor(4096, 1, 1)
      const dec = new DengarDecoder(ctx.sampleRate)
      node.onaudioprocess = (e) => {
        const x = e.inputBuffer.getChannelData(0)
        let peak = 0
        for (let i = 0; i < x.length; i += 64) peak = Math.max(peak, Math.abs(x[i]))
        setLevel(peak)
        const r = dec.push(new Float32Array(x))
        if (!r) return
        const k = parsePayload(r.text)
        if (!k) return
        setHasil((h) => [{ ...k, mentah: r.text, jam: new Date().toLocaleTimeString('id-ID') }, ...h].slice(0, 5))
        beriTahu({ source_type: 'VAR', headline: `Kabar Gunung ${k.gunung} ${k.waktu}`, simulated: k.simulasi })
      }
      src.connect(node)
      node.connect(ctx.destination)
      stop.current = () => {
        node.disconnect()
        src.disconnect()
        stream.getTracks().forEach((t) => t.stop())
        void ctx.close()
        setAktif(false)
        setLevel(0)
      }
      setAktif(true)
    } catch {
      setGalat('Mikrofon tidak bisa dibuka. Izinkan akses mikrofon untuk halaman ini.')
    }
  }

  function ujiBunyi() {
    const ctx = new AudioContext()
    const x = encode('GT|UJI00000|UJI|00/00 00:00|0000000|SIM', ctx.sampleRate)
    const buf = ctx.createBuffer(1, x.length, ctx.sampleRate)
    buf.copyToChannel(x, 0)
    const s = ctx.createBufferSource()
    s.buffer = buf
    s.connect(ctx.destination)
    s.onended = () => void ctx.close()
    s.start()
  }

  return (
    <Screen title="Dengar kentongan" subtitle="Tangkap kabar dari pengeras suara desa, tanpa internet">
      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Cara pakai">
          <ol className="list-decimal space-y-2 pl-5 text-[15px] leading-relaxed">
            <li>Buka halaman ini saat masih ada sinyal, supaya tersimpan di HP (bisa dibuka lagi tanpa internet).</li>
            <li>Saat pengumuman dari masjid/balai desa, tekan <strong>Mulai mendengar</strong>.</li>
            <li>Sesudah pengumuman suara terdengar bunyi “tiit-tiit” ±10 detik. HP akan menampilkan kabarnya.</li>
            <li>Cocokkan kode cek di halaman <Link to="/cek">Cek keaslian</Link> bila sinyal sudah ada.</li>
          </ol>
          <div className="mt-5 flex flex-wrap gap-2">
            {aktif ? (
              <button className="btn" onClick={() => stop.current()}>
                <MicOff aria-hidden="true" /> Berhenti
              </button>
            ) : (
              <button className="btn" onClick={() => void mulai()}>
                <Mic aria-hidden="true" /> Mulai mendengar
              </button>
            )}
            <button className="btn-secondary" onClick={ujiBunyi}>
              Uji bunyi
            </button>
          </div>
          {aktif && (
            <div className="mt-4" aria-hidden="true">
              <div className="h-2 rounded bg-garis">
                <div className="h-2 rounded bg-teal" style={{ width: `${Math.min(100, level * 300)}%` }} />
              </div>
              <p className="mt-1 text-sm text-batu">Mendengarkan… dekatkan HP ke pengeras suara.</p>
            </div>
          )}
          {galat && <Notice>{galat}</Notice>}
          <p className="mt-4 text-sm text-batu">Suara diolah di HP ini saja, tidak direkam dan tidak dikirim.</p>
        </Panel>
        <Panel title="Kabar yang tertangkap">
          <div aria-live="assertive">
            {hasil.length === 0 ? (
              <p className="text-batu">Belum ada kabar tertangkap.</p>
            ) : (
              <ul className="space-y-3">
                {hasil.map((h) => (
                  <li key={h.mentah + h.jam} className="rounded-xl border border-garis p-4">
                    {h.simulasi && <p className="font-bold text-sim">SIMULASI — bukan kejadian nyata</p>}
                    <p className="text-lg font-extrabold">Kabar Gunung {h.gunung.charAt(0) + h.gunung.slice(1).toLowerCase()}</p>
                    <p>Diterbitkan {h.waktu} WIB · wilayah {h.wilayah}</p>
                    <p className="mt-2">
                      Kode cek: <code className="font-mono font-bold">{h.kode}</code>
                    </p>
                    <p className="mt-2 text-sm">Ikuti arahan perangkat desa dan BPBD. Tertangkap pukul {h.jam}.</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <p className="mt-4 text-sm text-batu">
            Sumber: {SOURCE_NAME}. {DISCLAIMER}
          </p>
        </Panel>
      </div>
    </Screen>
  )
}

/* ---------------- /papan/:regionId: videotron/TV desa ---------------- */
type Papan = {
  wilayah: { id: string; nama: string }
  kabar: { id: string; judul: string; ringkas: string; kode_cek: string; gunung: string | null; waktu: string | null }[]
  gunung: { kode: string; nama: string; level: number | null; status: string | null; sejak?: string | null }[]
  status_attribution?: Attribution | null
  pengungsian: { nama: string; kapasitas: number; titik_kumpul: boolean }[]
  langganan: { sms: string | null; wa: string | null; ketik: string }
  disclaimer: string
}

function Jam() {
  const [t, setT] = useState(() => new Date())
  useEffect(() => {
    const id = window.setInterval(() => setT(new Date()), 1000)
    return () => window.clearInterval(id)
  }, [])
  return <span className="jam">{t.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit' })} WIB</span>
}

export function PapanPage() {
  const { regionId = '' } = useParams()
  const q = useData<Papan>(`/api/public/papan/${regionId}`, Boolean(regionId), 30000)
  const [slide, setSlide] = useState(0)
  const p = q.data?.data
  const n = p ? Math.max(1, p.kabar.length) + 1 : 1
  useEffect(() => {
    const id = window.setInterval(() => setSlide((s) => (s + 1) % n), 15000)
    return () => window.clearInterval(id)
  }, [n])
  useEffect(() => {
    document.title = p ? `Papan ${p.wilayah.nama} · Gethok Tular` : 'Papan desa · Gethok Tular'
  }, [p])

  if (!p) {
    return (
      <div className="papan">
        <header>
          <h1>Gethok Tular</h1>
          <Jam />
        </header>
        <main>{q.error ? 'Papan belum dapat dimuat. Mencoba lagi…' : 'Memuat…'}</main>
        <footer />
      </div>
    )
  }
  const k = p.kabar[slide % Math.max(1, p.kabar.length)]
  const showShelter = slide === n - 1
  const statusSource = p.status_attribution ?? q.data?.attribution
  return (
    <div className="papan" role="main" aria-live="polite">
      <header>
        <h1>Kec. {p.wilayah.nama}</h1>
        <Jam />
      </header>
      <main>
        {API_MODE === 'mock' && <p>Data contoh Gethok Tular · hanya untuk latihan</p>}
        {p.gunung.map((g) => (
          <div className="gunung" key={g.kode}>
            <Mountain aria-hidden="true" />
            <span>Gunung {g.nama}</span>
            {g.status && <span className={`lvl lvl-${g.level}`}>{g.status}</span>}
            {g.sejak && <span>Laporan terakhir {formatTanggalZona(g.sejak)}</span>}
          </div>
        ))}
        {p.gunung.length > 0 && (
          <SourceBadge
            attribution={statusSource && { ...statusSource, stale: statusSource.stale || q.isRefetchError }}
            simulated={q.data?.simulated}
          />
        )}
        {showShelter ? (
          <section>
            <p className="kabar-judul">Tempat pengungsian &amp; titik kumpul</p>
            <ul className="kabar-isi">
              {p.pengungsian.map((s) => (
                <li key={s.nama}>
                  {s.titik_kumpul ? 'Titik kumpul' : 'Pengungsian'}: {s.nama} (kapasitas {s.kapasitas})
                </li>
              ))}
              {p.pengungsian.length === 0 && <li>Tanyakan perangkat desa.</li>}
            </ul>
          </section>
        ) : k ? (
          <section>
            <p className="kabar-judul">{k.judul}</p>
            <p className="kabar-isi">{k.ringkas}</p>
            <p className="kabar-isi">Kode cek: {k.kode_cek}</p>
          </section>
        ) : (
          <section>
            <p className="kabar-judul">Belum ada kabar baru untuk kecamatan ini.</p>
          </section>
        )}
        <p>
          Kabar lewat SMS: ketik <strong>{p.langganan.ketik}</strong>
          {p.langganan.sms ? ` ke ${p.langganan.sms}` : ' ke nomor desa'}
        </p>
      </main>
      <footer>
        <span>
          {p.disclaimer} · {q.data?.simulated ? 'MODE SIMULASI — bukan kejadian nyata · ' : ''}Gethok Tular
        </span>
      </footer>
    </div>
  )
}

/* ---------------- /wisata/:code: wisatawan & pendaki ---------------- */
type Wisata = { gunung: string; topic: string; ntfy_url: string; sms: { nomor: string | null; ketik: string }; petunjuk: string[] }

export function WisataPage() {
  const { code = 'MER' } = useParams()
  const q = useData<Wisata>(`/api/public/wisata/${code.toUpperCase()}`, true, 0)
  const w = q.data?.data
  return (
    <Screen title="Kabar untuk wisatawan" subtitle="Langganan per gunung, tanpa akun dan tanpa data pribadi">
      <DataState pending={q.isPending} error={q.error}>
        {w && (
          <div className="grid gap-5 lg:grid-cols-2">
            <Panel title={`Gunung ${w.gunung}`}>
              <QrCode value={w.ntfy_url} label={`QR langganan kabar gunung ${w.gunung}`} />
              <a className="btn mt-4 w-full" href={w.ntfy_url}>
                <Smartphone aria-hidden="true" /> Buka di aplikasi ntfy
              </a>
              <p className="mt-3 text-sm text-batu">
                Cetak halaman ini untuk ditempel di basecamp, loket tiket, dan jip wisata.
              </p>
            </Panel>
            <Panel title="Tanpa internet?">
              <p>
                Kirim SMS <strong>{w.sms.ketik}</strong> {w.sms.nomor ? `ke ${w.sms.nomor}` : 'ke nomor gerbang desa/BPBD'}.
                Ketik <strong>BERHENTI</strong> untuk berhenti.
              </p>
              <ul className="mt-4 list-disc space-y-1 pl-5">
                {w.petunjuk.map((t) => (
                  <li key={t}>{t}</li>
                ))}
              </ul>
              <p className="mt-4 text-sm text-batu">
                Sumber: {SOURCE_NAME}. {DISCLAIMER}
              </p>
            </Panel>
          </div>
        )}
      </DataState>
    </Screen>
  )
}

/* ---------------- /akses: tuli, netra, lansia ---------------- */
const OPSI: { key: keyof AksesSetting; label: string; desc: string }[] = [
  { key: 'getar', label: 'Getar', desc: 'Panjang ×3 = kabar letusan/VONA/laporan khusus. Pendek ×2 = laporan rutin.' },
  { key: 'kedip', label: 'Kedip layar', desc: 'Layar berkedip kuning-merah saat kabar baru (untuk warga tuli).' },
  { key: 'bacakan', label: 'Bacakan kabar', desc: 'HP membacakan kabar dengan suara (untuk warga netra).' },
  { key: 'kontras', label: 'Kontras tinggi', desc: 'Latar hitam, huruf putih.' },
  { key: 'hurufBesar', label: 'Huruf besar', desc: 'Semua huruf 25% lebih besar.' },
]

export function AksesPage() {
  const [s, setS] = useState<AksesSetting>(readAkses)
  const ubah = (k: keyof AksesSetting) => {
    const next = { ...s, [k]: !s[k] }
    setS(next)
    saveAkses(next)
  }
  return (
    <Screen title="Aksesibilitas" subtitle="Kabar yang terasa, terlihat, dan terdengar">
      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Pengaturan di HP ini">
          <ul className="space-y-3">
            {OPSI.map((o) => (
              <li key={o.key}>
                <label className="flex items-start gap-3 text-[15px]">
                  <input type="checkbox" className="mt-1 h-6 w-6" checked={s[o.key]} onChange={() => ubah(o.key)} />
                  <span>
                    <strong>{o.label}</strong>
                    <br />
                    <span className="text-batu">{o.desc}</span>
                  </span>
                </label>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-sm text-batu">Disimpan di HP ini saja, tidak dikirim ke server.</p>
        </Panel>
        <Panel title="Coba">
          <div className="flex flex-wrap gap-2">
            <button
              className="btn"
              onClick={() =>
                beriTahu(
                  { source_type: 'VEN', headline: 'Contoh: Kejadian letusan Gunung Merapi', text_verbatim: 'Ini hanya uji coba.', simulated: true },
                  s,
                )
              }
            >
              <Accessibility aria-hidden="true" /> Uji kabar penting
            </button>
            <button
              className="btn-secondary"
              onClick={() => beriTahu({ source_type: 'VAR', headline: 'Contoh: Laporan aktivitas', simulated: true }, s)}
            >
              Uji laporan rutin
            </button>
          </div>
          <p className="mt-4 text-sm">
            Pola getar penting: {POLA_GETAR.penting.join('-')} ms · rutin: {POLA_GETAR.rutin.join('-')} ms
          </p>
          <ul className="mt-4 space-y-2 text-[15px]">
            <li>
              <Ear aria-hidden="true" className="inline h-4 w-4" /> Tidak punya HP pintar? Minta perangkat desa
              mendaftarkan nomor Anda untuk SMS.
            </li>
            <li>
              <Tv aria-hidden="true" className="inline h-4 w-4" /> Papan videotron desa menampilkan kabar dengan huruf
              besar dan teks berjalan.
            </li>
            <li>
              <ShieldCheck aria-hidden="true" className="inline h-4 w-4" /> Pengumuman masjid kini juga dibacakan dengan
              suara dan bisa ditangkap HP lewat halaman <Link to="/dengar">Dengar kentongan</Link>.
            </li>
          </ul>
        </Panel>
      </div>
    </Screen>
  )
}
