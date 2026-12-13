import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { MessageSquareText, Send, Trash2, UserPlus } from 'lucide-react'
import { api } from '../../api/client'
import { API_MODE } from '../../api/config'
import { useData } from '../../api/operations'
import { useVolcanoes } from '../../api/queries'
import type { DemoRegion, KanalStatus, Pelanggan } from '../../api/sains'
import type { Envelope } from '../../api/types'
import { useAuth } from '../../auth/context'
import { DataState, Metric, Notice, Panel, Screen } from '../../components/Workspace'
import { formatWaktu } from '../../lib/time'

const CHANNEL: Record<'sms' | 'wa', string> = { sms: 'SMS', wa: 'WhatsApp' }

function title(name: string) {
  return name.charAt(0) + name.slice(1).toLowerCase()
}

export default function KanalPage() {
  const { user, can } = useAuth()
  const qc = useQueryClient()
  const status = useData<KanalStatus>('/api/ops/kanal/status', true, 30_000)
  const regions = useData<DemoRegion[]>('/api/public/regions/demo', true, 0)
  const volcanoes = useVolcanoes()
  const scope = user?.region_scope ?? []
  const all = user?.role === 'admin' || scope.includes('*')
  const districts = (regions.data?.data ?? []).filter((r) => all || scope.some((s) => r.id.startsWith(s)))
  const volcanoTopics = (volcanoes.data?.data ?? [])
    .filter((v) => /^[A-Z]{3,4}$/.test(v.code))
    .map((v) => ({ id: `G:${v.code}`, label: `Gunung ${v.name} (wisatawan/pendaki)` }))
  const topics = [...districts.map((r) => ({ id: r.id, label: `Kec. ${title(r.name)}` })), ...volcanoTopics]

  const [topic, setTopic] = useState('')
  const current = topic || topics[0]?.id || ''
  const list = useData<Pelanggan[]>(`/api/ops/kanal/pelanggan?topic=${encodeURIComponent(current)}`, Boolean(current), 30_000)

  const [phone, setPhone] = useState('')
  const [channel, setChannel] = useState<'sms' | 'wa'>('sms')
  const [consent, setConsent] = useState(false)
  const [formError, setFormError] = useState('')
  const [message, setMessage] = useState('')

  const refresh = () => qc.invalidateQueries({ queryKey: ['data'] })
  const add = useMutation({
    mutationFn: (body: unknown) => api.post<Envelope<{ id: string; nomor: string }>>('/api/ops/kanal/pelanggan', body),
    onSuccess: async (r) => {
      setPhone('')
      setConsent(false)
      setMessage(`Nomor ${r.data.nomor} didaftarkan.`)
      await refresh()
    },
  })
  const remove = useMutation({
    mutationFn: (id: string) => api.delete<Envelope<{ id: string }>>(`/api/ops/kanal/pelanggan/${encodeURIComponent(id)}`),
    onSuccess: async () => {
      setMessage('Langganan dihentikan.')
      await refresh()
    },
  })
  const [testChannel, setTestChannel] = useState<'sms' | 'wa'>('sms')
  const test = useMutation({
    mutationFn: (ch: 'sms' | 'wa') => api.post<Envelope<{ ok: number; gagal: number }>>(`/api/ops/kanal/uji?channel=${ch}`),
  })

  function submit(e: FormEvent) {
    e.preventDefault()
    setMessage('')
    const digits = phone.replace(/[\s\-().]/g, '')
    if (!/^(\+?62|0)8\d{7,12}$/.test(digits)) return setFormError('Nomor HP Indonesia tidak sah (contoh 0812 3456 7890).')
    if (!consent) return setFormError('Centang persetujuan warga sebelum mendaftarkan nomor.')
    if (!current) return setFormError('Pilih wilayah atau gunung terlebih dahulu.')
    setFormError('')
    add.mutate({ phone: digits, channel, topic: current, consent: true })
  }

  const s = status.data?.data
  const totals = (s?.pelanggan ?? []).reduce((n, r) => ({ sms: n.sms + r.sms, wa: n.wa + r.wa }), { sms: 0, wa: 0 })
  const currentLabel = topics.find((t) => t.id === current)?.label ?? current

  return (
    <Screen title="Kanal SMS/WA" subtitle="Kabar MAGMA ke HP warga tanpa internet; nomor selalu disamarkan">
      <DataState pending={status.isPending} error={status.error}>
        {s && (
          <div className="mb-5 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Metric label="Gerbang SMS" value={s.sms_aktif ? 'Aktif' : 'Belum diatur'} />
            <Metric label="WhatsApp" value={s.wa_aktif ? 'Aktif' : 'Belum diatur'} />
            <Metric label="Pelanggan SMS" value={totals.sms} />
            <Metric label="Pelanggan WhatsApp" value={totals.wa} />
          </div>
        )}
        <div className="split">
          <Panel title="Pelanggan per wilayah">
            {s?.pelanggan.length ? (
              <div className="overflow-auto" role="region" aria-label="Tabel jumlah pelanggan per wilayah" tabIndex={0}>
                <table className="w-full text-left text-sm [&_td]:py-2 [&_th]:pb-2 [&_th]:text-xs [&_th]:text-batu [&_tr]:border-b [&_tr]:border-garis">
                  <thead>
                    <tr>
                      <th scope="col">Wilayah/topik</th>
                      <th scope="col">SMS</th>
                      <th scope="col">WhatsApp</th>
                      <th scope="col">
                        <span className="sr-only">Aksi</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {s.pelanggan.map((r) => (
                      <tr key={r.topic}>
                        <td className="font-bold">{r.label}</td>
                        <td className="tabular">{r.sms}</td>
                        <td className="tabular">{r.wa}</td>
                        <td className="text-right">
                          <button type="button" className="text-action text-sm underline" onClick={() => setTopic(r.topic)}>
                            Lihat daftar
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-batu">Belum ada pelanggan di wilayah Anda.</p>
            )}

            <h3 className="mt-6 mb-3 text-base font-bold">Daftar nomor · {currentLabel}</h3>
            <DataState pending={Boolean(current) && list.isPending} error={list.error}>
              {list.data?.data.length ? (
                <ul className="divide-y divide-garis" aria-label={`Nomor terdaftar di ${currentLabel}`}>
                  {list.data.data.map((p) => (
                    <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                      <div>
                        <p className="tabular font-bold">{p.nomor}</p>
                        <p className="text-xs text-batu">
                          {CHANNEL[p.channel]} · daftar lewat {p.sumber}
                          {p.sejak ? ` · sejak ${formatWaktu(p.sejak)}` : ''}
                        </p>
                      </div>
                      <button
                        type="button"
                        className="btn-secondary !min-h-11 !px-3 text-sm"
                        aria-label={`Hentikan langganan ${p.nomor}`}
                        disabled={remove.isPending}
                        onClick={() => {
                          if (window.confirm(`Hentikan langganan ${p.nomor} (${CHANNEL[p.channel]})?`)) remove.mutate(p.id)
                        }}
                      >
                        <Trash2 aria-hidden="true" />
                        Hapus
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-batu">Belum ada nomor untuk topik ini.</p>
              )}
            </DataState>
            {remove.error && <Notice>{remove.error.message}</Notice>}
          </Panel>

          <div className="grid gap-5">
            <Panel title="Daftarkan warga">
              <form onSubmit={submit} noValidate>
                <label htmlFor="kanal-topic">Wilayah atau gunung</label>
                <select id="kanal-topic" value={current} onChange={(e) => setTopic(e.target.value)}>
                  {!topics.length && <option value="">Memuat wilayah…</option>}
                  {topics.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.label}
                    </option>
                  ))}
                </select>
                <label htmlFor="kanal-phone" className="mt-4">
                  Nomor HP warga
                </label>
                <input
                  id="kanal-phone"
                  type="tel"
                  inputMode="tel"
                  autoComplete="off"
                  placeholder="0812 3456 7890"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                />
                <fieldset className="mt-4">
                  <legend className="mb-2 text-xs font-bold text-batu">Kanal</legend>
                  <div className="flex gap-4">
                    {(['sms', 'wa'] as const).map((c) => (
                      <label key={c} className="!mb-0 flex items-center gap-2 text-sm font-semibold text-basal">
                        <input
                          type="radio"
                          name="kanal-channel"
                          value={c}
                          checked={channel === c}
                          onChange={() => setChannel(c)}
                          className="!min-h-0 !w-5 !p-0 accent-navy"
                        />
                        {CHANNEL[c]}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <label className="mt-4">
                  <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} required />
                  <span>
                    <strong>Warga sudah setuju lisan</strong> untuk menerima kabar gunung api lewat {CHANNEL[channel]} dan
                    tahu cara berhenti (balas BERHENTI).
                  </span>
                </label>
                {formError && (
                  <p role="alert" className="mt-2 text-sm font-semibold text-sim">
                    {formError}
                  </p>
                )}
                <button type="submit" className="btn mt-4 w-full" disabled={add.isPending || !consent}>
                  <UserPlus aria-hidden="true" />
                  {add.isPending ? 'Menyimpan…' : 'Daftarkan nomor'}
                </button>
                {add.error && <Notice>{add.error.message}</Notice>}
                <p role="status" className="mt-3 text-sm">
                  {message}
                </p>
                <p className="mt-2 text-xs leading-relaxed text-batu">
                  Nomor disimpan terenkripsi dan hanya ditampilkan 4 digit terakhir. Warga juga bisa mendaftar sendiri
                  dengan SMS <span className="font-mono">DAFTAR &lt;nama kecamatan&gt;</span>.
                </p>
              </form>
            </Panel>

            {can('bpbd') && (
              <Panel title="Kirim pesan uji">
                <p className="text-sm">
                  Pesan uji hanya dikirim ke {s?.nomor_uji_simulasi ?? 0} nomor uji tim, bukan ke warga. Isi: “[UJI]
                  Gethok Tular: kanal SMS/WA berfungsi. Bukan kabar gunung api.”
                </p>
                <label htmlFor="kanal-test-channel" className="mt-4">
                  Kanal uji
                </label>
                <select id="kanal-test-channel" value={testChannel} onChange={(e) => setTestChannel(e.target.value as 'sms' | 'wa')}>
                  <option value="sms">SMS</option>
                  <option value="wa">WhatsApp</option>
                </select>
                <button
                  type="button"
                  className="btn-secondary mt-4 w-full"
                  disabled={test.isPending}
                  onClick={() => {
                    if (window.confirm(`Kirim pesan uji ${CHANNEL[testChannel]} ke nomor uji tim?`)) test.mutate(testChannel)
                  }}
                >
                  <Send aria-hidden="true" />
                  Kirim pesan uji
                </button>
                {test.error && <Notice>{test.error.message}</Notice>}
                {test.data && (
                  <Notice>
                    {test.data.data.ok} terkirim, {test.data.data.gagal} gagal
                    {API_MODE === 'mock' ? ' (mode contoh, tidak ada SMS yang benar-benar dikirim).' : '.'}
                  </Notice>
                )}
              </Panel>
            )}
          </div>
        </div>
        <p className="mt-5 flex items-start gap-2 text-[12.5px] text-batu">
          <MessageSquareText className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          Isi kabar diteruskan dari MAGMA Indonesia, PVMBG. Gethok Tular bukan kanal peringatan resmi PVMBG.
        </p>
      </DataState>
    </Screen>
  )
}
