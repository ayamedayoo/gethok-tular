import { CheckCheck, Clock3, Radar } from 'lucide-react'
import { API_MODE } from '../../api/config'
import { useData } from '../../api/operations'
import type { ImpactMetrics, LagSummary } from '../../api/types'
import { DataSource, DataState, Notice, Panel, Screen } from '../../components/Workspace'
import { formatTanggal, formatWaktu } from '../../lib/time'

const CHANNELS: Record<string, string> = {
  sse: 'Layar yang sedang terbuka',
  feed: 'Feed RSS, CAP, GeoJSON',
  ntfy: 'Notifikasi HP (ntfy)',
  mesh: 'Kentongan desa (LoRa)',
}

/** Detik menjadi teks pendek: "52 dtk", "1 mnt 1 dtk", "2 jam 5 mnt". */
function durasi(s: number | null): string {
  if (s == null) return '—'
  if (s < 60) return `${Math.round(s)} dtk`
  if (s < 3600) {
    const m = Math.floor(s / 60)
    const d = Math.round(s % 60)
    return d ? `${m} mnt ${d} dtk` : `${m} mnt`
  }
  const h = Math.floor(s / 3600)
  const m = Math.round((s % 3600) / 60)
  return m ? `${h} jam ${m} mnt` : `${h} jam`
}

export default function DampakPage() {
  const q = useData<ImpactMetrics>('/api/public/impact', true, 60000)
  const m = q.data?.data
  return (
    <Screen title="Ukuran keberhasilan" subtitle="Jeda deteksi, pengiriman kabar, dan konfirmasi kentongan">
      <DataState pending={q.isPending} error={q.error}>
        {m && (
          <>
            {API_MODE === 'mock' && (
              <Notice>Mode contoh: angka di halaman ini contoh latihan. Di server, angka dihitung dari kabar dan pengiriman nyata.</Notice>
            )}
            <div className="impact-hero">
              <HeroTile
                icon={Clock3}
                label="MAGMA terbit sampai pengiriman"
                value={durasi(m.end_to_end.median_s)}
                note={tail(m.end_to_end, 'kabar')}
                primary
              />
              <HeroTile
                icon={Radar}
                label="MAGMA terbit sampai terdeteksi"
                value={durasi(m.detect_lag.median_s)}
                note={tail(m.detect_lag, 'kabar')}
              />
              <HeroTile
                icon={CheckCheck}
                label="Pesan kentongan dikonfirmasi node"
                value={m.kentongan_ack.rate == null ? '—' : `${Math.round(m.kentongan_ack.rate * 100)}%`}
                note={
                  m.kentongan_ack.sent
                    ? `${m.kentongan_ack.acked} dari ${m.kentongan_ack.sent} pesan · median balasan ${durasi(m.kentongan_ack.lag.median_s)}`
                    : 'Belum ada pesan kentongan'
                }
              />
            </div>

            <p className="calc-label mt-3">Waktu pengiriman belum membuktikan pesan diterima di HP. Konfirmasi perangkat dicatat melalui ACK kentongan.</p>
            {Object.values(m.delivery_failures ?? {}).some((n) => n > 0) && <Notice>
              {Object.values(m.delivery_failures ?? {}).reduce((a, b) => a + b, 0)} pengiriman gagal; tidak masuk perhitungan jeda kirim.
            </Notice>}

            <div className="split mt-6">
              <Panel title="Jeda kirim per kanal">
                <p className="text-sm text-batu">Dari kabar terdeteksi sampai pesan terkirim. Batang = median, garis tipis = 90% pesan.</p>
                <ChannelBars channels={m.send_lag_by_channel} />
              </Panel>
              <Panel title="Pemakaian API MAGMA">
                <p className="impact-coverage">
                  <strong className="tabular">{m.magma_endpoints.called}</strong>
                  <span> dari {m.magma_endpoints.registered} endpoint terdaftar dipanggil dalam {m.window_days} hari</span>
                </p>
                <EndpointBars calls={m.magma_endpoints.calls} />
                {m.magma_endpoints.not_called.length > 0 && (
                  <details className="impact-unused">
                    <summary>{m.magma_endpoints.not_called.length} endpoint belum dipakai</summary>
                    <p className="font-mono text-xs leading-relaxed">{m.magma_endpoints.not_called.join(', ')}</p>
                  </details>
                )}
              </Panel>
            </div>

            <Panel title="Cara menghitung" className="mt-6">
              <dl className="impact-defs">
                <dt>Kabar dihitung</dt>
                <dd>
                  {m.alerts.total} kabar sejak {formatTanggal(m.since)} (
                  {Object.entries(m.alerts.by_type)
                    .map(([k, n]) => `${k} ${n}`)
                    .join(', ')}
                  )
                </dd>
                {Object.entries(m.definitions).map(([k, v]) => (
                  <div key={k} className="contents">
                    <dt>{LABEL[k] ?? k}</dt>
                    <dd>{v}</dd>
                  </div>
                ))}
              </dl>
              <p className="calc-label mt-4">
                Angka agregat tanpa data pribadi, dihitung ulang tiap permintaan ({formatWaktu(m.computed_at)}).
                Jeda di atas 7 hari dibuang karena biasanya jam sumber yang salah.
              </p>
              <DataSource attribution={q.data?.attribution} simulated={q.data?.simulated} />
            </Panel>
          </>
        )}
      </DataState>
    </Screen>
  )
}

const LABEL: Record<string, string> = {
  detect_lag: 'Jeda deteksi',
  send_lag_by_channel: 'Jeda kirim',
  end_to_end: 'Ujung ke ujung',
  kentongan_ack: 'Konfirmasi kentongan',
}

function tail(l: LagSummary, unit: string) {
  return l.n ? `90% dalam ${durasi(l.p90_s)} · ${l.n} ${unit}` : 'Belum ada data'
}

function HeroTile({
  icon: Icon,
  label,
  value,
  note,
  primary = false,
}: {
  icon: typeof Clock3
  label: string
  value: string
  note: string
  primary?: boolean
}) {
  return (
    <div className={`impact-tile ${primary ? 'is-primary' : ''}`}>
      <p className="impact-tile-label">
        <Icon aria-hidden="true" />
        {label}
      </p>
      <p className="impact-tile-value tabular">{value}</p>
      <p className="impact-tile-note">{note}</p>
    </div>
  )
}

function ChannelBars({ channels }: { channels: Record<string, LagSummary> }) {
  const rows = Object.entries(channels).filter(([, l]) => l.n > 0)
  if (!rows.length) return <p className="mt-4 text-sm text-batu">Belum ada pengiriman.</p>
  const scale = Math.max(...rows.map(([, l]) => l.p90_s ?? l.median_s ?? 0), 1)
  rows.sort((a, b) => (a[1].median_s ?? 0) - (b[1].median_s ?? 0))
  return (
    <ul className="impact-bars">
      {rows.map(([ch, l]) => (
        <li
          key={ch}
          title={`${CHANNELS[ch] ?? ch}: median ${durasi(l.median_s)}, 90% ${durasi(l.p90_s)}, maks ${durasi(l.max_s)}, ${l.n} pesan`}
        >
          <div className="impact-bar-head">
            <span>{CHANNELS[ch] ?? ch}</span>
            <strong className="tabular">{durasi(l.median_s)}</strong>
          </div>
          <div className="impact-track">
            <i style={{ width: `${(100 * (l.median_s ?? 0)) / scale}%` }} />
            {l.p90_s != null && <b style={{ left: `${(100 * l.p90_s) / scale}%` }} aria-hidden="true" />}
          </div>
          <small className="tabular">90% dalam {durasi(l.p90_s)} · {l.n} pesan</small>
        </li>
      ))}
    </ul>
  )
}

function EndpointBars({ calls }: { calls: Record<string, number> }) {
  const rows = Object.entries(calls).slice(0, 8)
  const top = Math.max(...rows.map(([, n]) => n), 1)
  return (
    <ul className="impact-bars is-compact">
      {rows.map(([name, n]) => (
        <li key={name} title={`${name}: ${n.toLocaleString('id-ID')} panggilan`}>
          <div className="impact-bar-head">
            <code>{name}</code>
            <strong className="tabular">{n.toLocaleString('id-ID')}</strong>
          </div>
          <div className="impact-track">
            <i style={{ width: `${(100 * n) / top}%` }} />
          </div>
        </li>
      ))}
    </ul>
  )
}
