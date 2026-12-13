import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { useData, usePost } from '../../api/operations'
import { DataSource, Notice, Panel, Screen } from '../../components/Workspace'
import { formatWaktu } from '../../lib/time'
import { QrScanner } from '../../components/QrScanner'
import { verificationQr } from '../../lib/qr'
import { wordDiff } from '../../lib/wordDiff'
import { API_BASE_URL, API_MODE } from '../../api/config'
import {
  Search,
  ShieldCheck,
  ShieldQuestion,
  ShieldAlert,
  KeyRound,
  ScrollText,
  UserRoundSearch,
  MapPin,
} from 'lucide-react'

type Verification = {
  result: 'match' | 'changed' | 'missing' | 'ambiguous'
  expected: string | null
  report: string
  issued_at: string
  message?: string
  signature_valid?: boolean
}
export function VerifyPage() {
  const [params] = useSearchParams()
  const [text, setText] = useState(params.get('code') ?? '')
  const q = usePost<Verification>('/api/public/verify')
  const d = q.data?.data
  const [scanError, setScanError] = useState('')
  return (
    <Screen
      title="Cek keaslian pesan"
      subtitle="Periksa pesan yang diteruskan Gethok Tular"
    >
      <Panel className="mx-auto max-w-3xl">
        <div className="form-intro">
          <span>
            <ShieldCheck aria-hidden="true" />
          </span>
          <div>
            <h2>Periksa sebelum meneruskan</h2>
            <p>Kode pendek atau teks pesan lengkap.</p>
          </div>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            const value = text.trim()
            q.mutate(
              /^[A-Fa-f0-9]{4,8}$/.test(value)
                ? { code: value }
                : { text: value },
            )
          }}
        >
          <label htmlFor="verify-text">Teks pesan atau kode keaslian</label>
          <textarea
            id="verify-text"
            required
            rows={5}
            maxLength={5000}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Contoh A1F3"
          />
          <button className="btn mt-4 w-full" disabled={q.isPending}>
            <ShieldCheck aria-hidden="true" />
            {q.isPending ? 'Memeriksa…' : 'Periksa'}
          </button>
        </form>
        <div className="verify-scan">
          <div><strong>Punya QR pesan?</strong><p>Pindai langsung atau pilih gambar dari perangkat.</p></div>
          <QrScanner onScan={(raw) => {
            const code = verificationQr(raw)
            if (!code) { setScanError('QR tidak berisi kode keaslian Gethok Tular. Tempel teks pesan untuk memeriksanya.'); return }
            setScanError('')
            setText(code)
            q.mutate({ code })
          }} />
          {scanError && <p className="field-error" role="alert">{scanError}</p>}
        </div>
        {q.error && <Notice>{q.error.message}</Notice>}
        {d && (
          <div
            role="status"
            className={`verification-result result-${d.result}`}
          >
            <span className="result-symbol">
              {d.result === 'match' ? (
                <ShieldCheck aria-hidden="true" />
              ) : d.result === 'changed' ? (
                <ShieldAlert aria-hidden="true" />
              ) : (
                <ShieldQuestion aria-hidden="true" />
              )}
            </span>
            <h2 className="text-lg font-bold">
              {d.message ??
                (d.result === 'match'
                  ? `Pesan ini benar dikirim Gethok Tular pada ${formatWaktu(d.issued_at)} dan isinya sama dengan laporan MAGMA no. ${d.report}.`
                  : d.result === 'changed'
                    ? 'Mirip pesan Gethok Tular, tetapi ada perubahan'
                    : d.result === 'ambiguous'
                      ? 'Kode cocok dengan beberapa pesan. Tempel teks pesan lengkap.'
                      : 'Tidak ditemukan di log Gethok Tular. Periksa langsung di MAGMA Indonesia.')}
            </h2>
            {d.signature_valid === false && (
              <Notice>Tanda tangan pesan belum dapat diverifikasi.</Notice>
            )}
            {d.result === 'changed' && d.expected && (
              <>
                <h3 className="mt-4 text-sm font-bold">Bagian yang berbeda</h3>
                <p className="diff-text mt-2">
                  {wordDiff(d.expected, text).map((part, i) =>
                    part.kind === 'same' ? (
                      <span key={i}>{part.text}</span>
                    ) : part.kind === 'removed' ? (
                      <del key={i} title="Teks asli">{part.text}</del>
                    ) : (
                      <ins key={i} title="Teks yang diubah">{part.text}</ins>
                    ),
                  )}
                </p>
                <ul className="diff-legend" aria-label="Keterangan selisih">
                  <li><del>asli</del> tercatat di log</li>
                  <li><ins>diubah</ins> ada di pesan yang diterima</li>
                </ul>
              </>
            )}
            <DataSource
              attribution={q.data?.attribution}
              simulated={q.data?.simulated}
            />
          </div>
        )}
        <div className="verify-proof">
          <p>Setiap pesan Gethok Tular ditandatangani Ed25519 dan dicatat berantai. Siapa pun bisa memeriksa ulang.</p>
          <ul>
            {[
              { path: 'log', label: 'Log transparansi', icon: ScrollText },
              { path: 'keys', label: 'Kunci publik', icon: KeyRound },
            ].map(({ path, label, icon: Icon }) => (
              <li key={path}>
                {API_MODE === 'live' ? (
                  <a href={`${API_BASE_URL}/api/public/${path}`}>
                    <Icon aria-hidden="true" />
                    {label}
                  </a>
                ) : (
                  <span>
                    <Icon aria-hidden="true" />
                    {label}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      </Panel>
    </Screen>
  )
}
export function FamilyPage() {
  const [input, setInput] = useState('')
  const [name, setName] = useState('')
  const q = useData<{ shelter_name: string; since: string }[]>(
    `/api/public/family-search?name=${encodeURIComponent(name)}`,
    name.length >= 3,
    60000,
  )
  return (
    <Screen
      title="Cari keluarga"
      subtitle="Hasil mengikuti persetujuan saat check-in"
    >
      <Panel className="mx-auto max-w-xl">
        <div className="form-intro">
          <span>
            <UserRoundSearch aria-hidden="true" />
          </span>
          <div>
            <h2>Temukan lokasi pengungsian</h2>
            <p>Hanya keluarga yang menyetujui pencarian.</p>
          </div>
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            setName(input.trim())
          }}
        >
          <label htmlFor="family-name">Nama kepala keluarga</label>
          <input
            id="family-name"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            minLength={3}
            maxLength={80}
            required
          />
          <label className="mt-4" htmlFor="family-region">
            Kecamatan asal
          </label>
          <select id="family-region">
            <option>Cangkringan, Sleman</option>
          </select>
          <button className="btn mt-4 w-full" disabled={q.isFetching}>
            <Search aria-hidden="true" />
            {q.isFetching ? 'Mencari…' : 'Cari'}
          </button>
        </form>
        {q.isFetching && (
          <p role="status" className="mt-4">
            Mencari…
          </p>
        )}
        {q.error && <Notice>{q.error.message}</Notice>}
        {q.data && (
          <div role="status" className="mt-5">
            {q.data.data.length ? (
              q.data.data.map((r, i) => (
                <div className="family-result" key={i}>
                  <MapPin aria-hidden="true" />
                  <div>
                    <strong>Ada di Pengungsian {r.shelter_name}</strong>
                    <p>Sejak {formatWaktu(r.since)}</p>
                  </div>
                </div>
              ))
            ) : (
              <p className="rounded-panel bg-abu p-4 text-sm leading-relaxed text-batu">
                Belum ditemukan hasil yang dapat ditampilkan. Hasil tersedia
                bila keluarga sudah check-in dan mengizinkan pencarian.
              </p>
            )}
          </div>
        )}
      </Panel>
    </Screen>
  )
}
