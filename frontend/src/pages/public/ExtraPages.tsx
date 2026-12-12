import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { useData, usePost } from '../../api/operations'
import { DataSource, Notice, Panel, Screen } from '../../components/Workspace'
import { formatWaktu } from '../../lib/time'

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
  return (
    <Screen
      title="Cek keaslian pesan"
      subtitle="Periksa pesan yang diteruskan Gethok Tular"
    >
      <Panel className="mx-auto max-w-3xl">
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
            rows={6}
            maxLength={5000}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Contoh A1F3"
          />
          <button className="btn mt-4" disabled={q.isPending}>
            Periksa
          </button>
        </form>
        {q.error && <Notice>{q.error.message}</Notice>}
        {d && (
          <div role="status" className="mt-5 border-t border-garis pt-4">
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
            {d.result === 'changed' && (
              <>
                <h3 className="mt-4 text-sm font-bold">Pesan yang diperiksa</h3>
                <p className="mt-2 rounded bg-level-4-muda p-3 text-sm">
                  {text}
                </p>
                <h3 className="mt-4 text-sm font-bold">Pesan yang tercatat</h3>
                <p className="mt-2 rounded bg-nila-muda p-3 text-sm">
                  {d.expected}
                </p>
              </>
            )}
            <DataSource
              attribution={q.data?.attribution}
              simulated={q.data?.simulated}
            />
          </div>
        )}
      </Panel>
    </Screen>
  )
}
export function FamilyPage() {
  const [input, setInput] = useState('')
  const [name, setName] = useState('')
  const q = useData<{ shelter_name: string; since: string }[]>(
    `/api/public/family-search?name=${encodeURIComponent(name)}&region_id=3404070`,
    name.length >= 3,
    60000,
  )
  return (
    <Screen
      title="Cari keluarga"
      subtitle="Hasil mengikuti persetujuan saat check-in"
    >
      <Panel className="mx-auto max-w-xl">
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
          <button className="btn mt-4">Cari</button>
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
                <p className="border-t border-garis py-3" key={i}>
                  Ada di Pengungsian {r.shelter_name} sejak{' '}
                  {formatWaktu(r.since)}
                </p>
              ))
            ) : (
              <p>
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
