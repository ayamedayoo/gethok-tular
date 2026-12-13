import { useParams, Link } from 'react-router'
import { useState } from 'react'
import { ArrowLeft, Clock3, Share2, ShieldCheck } from 'lucide-react'
import { useData } from '../../api/operations'
import type { AlertDetail } from '../../api/types'
import { DataSource, DataState, Screen } from '../../components/Workspace'
import { AlertKind } from '../../components/AlertKind'
import { ALERT_LABELS } from '../../lib/alerts'
import { formatWaktu } from '../../lib/time'
import { teksLaporan } from '../../lib/teksLaporan'

export default function KabarPage() {
  const { id } = useParams()
  const q = useData<AlertDetail>(
    `/api/public/alerts/${encodeURIComponent(id ?? '')}`,
  )
  const [shared, setShared] = useState('')
  const d = q.data?.data
  async function share() {
    try {
      if (navigator.share)
        await navigator.share({
          title: d?.title,
          text: teksLaporan(d?.text_verbatim),
          url: location.href,
        })
      else {
        await navigator.clipboard.writeText(location.href)
        setShared('Tautan disalin.')
      }
    } catch {
      setShared('Tautan belum dibagikan.')
    }
  }
  return (
    <Screen
      title="Detail kabar"
      subtitle={d ? ALERT_LABELS[d.source_type] : 'Laporan kebencanaan'}
    >
      <DataState pending={q.isPending} error={q.error}>
        {d && (
          <article className="mx-auto max-w-4xl">
            <Link className="text-action mb-3" to="/kabar">
              <ArrowLeft aria-hidden="true" />
              Semua kabar
            </Link>
            <header className="report-hero">
              <AlertKind type={d.source_type} />
              <h2>{d.title}</h2>
              <p>
                <Clock3 aria-hidden="true" />
                {formatWaktu(d.source_issued_at)}
              </p>
              <div className="report-code">
                <ShieldCheck aria-hidden="true" />
                <span>Kode keaslian</span>
                <code>{d.short_code}</code>
              </div>
            </header>
            <div className="report-body">
              <DataSource
                attribution={q.data?.attribution}
                simulated={q.data?.simulated}
              />
              <h3 className="mt-6 text-lg font-extrabold">Isi laporan</h3>
              <p className="teks-verbatim mt-3 text-sm leading-[1.8] text-batu">
                {teksLaporan(d.text_verbatim)}
              </p>
              <div className="mt-7 grid gap-3 sm:grid-cols-2">
                <button className="btn" onClick={share}>
                  <Share2 aria-hidden="true" />
                  Bagikan kabar
                </button>
                <Link
                  className="btn-secondary"
                  to={`/cek?code=${d.short_code}`}
                >
                  <ShieldCheck aria-hidden="true" />
                  Periksa keaslian
                </Link>
              </div>
              {shared && (
                <p className="mt-4 text-sm" role="status">
                  {shared}
                </p>
              )}
            </div>
          </article>
        )}
      </DataState>
    </Screen>
  )
}
