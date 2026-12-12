import { useParams, Link } from 'react-router'
import { useState } from 'react'
import { useData } from '../../api/operations'
import type { AlertDetail } from '../../api/types'
import {
  DataSource,
  DataState,
  Panel,
  Screen,
} from '../../components/Workspace'
import { formatWaktu } from '../../lib/time'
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
          text: d?.text_verbatim,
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
    <Screen title="Detail kabar">
      <DataState pending={q.isPending} error={q.error}>
        {d && (
          <Panel className="mx-auto max-w-3xl">
            <span className="pill">{d.source_type}</span>
            <h2 className="mt-4 text-2xl font-bold">{d.title}</h2>
            <p className="my-3 text-sm text-batu">
              {formatWaktu(d.source_issued_at)}
            </p>
            <p className="whitespace-pre-line leading-relaxed">
              {d.text_verbatim}
            </p>
            <div className="my-5 flex flex-wrap items-center gap-3">
              <span className="font-mono text-lg font-bold">
                {d.short_code}
              </span>
              <Link className="btn-secondary" to={`/cek?code=${d.short_code}`}>
                Periksa keaslian
              </Link>
              <button className="btn" onClick={share}>
                Bagikan kabar
              </button>
            </div>
            {shared && <p role="status">{shared}</p>}
            <DataSource
              attribution={q.data?.attribution}
              simulated={q.data?.simulated}
            />
          </Panel>
        )}
      </DataState>
    </Screen>
  )
}
