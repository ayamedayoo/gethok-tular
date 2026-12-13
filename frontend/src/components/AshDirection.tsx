import { ArrowUp } from 'lucide-react'
import { ashDirection } from '../lib/ashDirection'

export function AshDirection({ source }: { source: string | null }) {
  const direction = ashDirection(source)
  return <div className="ash-direction">
    <div className="ash-compass" aria-hidden="true">
      <span>U</span>{direction ? <ArrowUp style={{ transform: `rotate(${direction.bearing}deg)` }} /> : <span className="ash-unknown">—</span>}
    </div>
    <div><span className="eyebrow">Gerak abu pada laporan</span>
      <strong>{direction?.label ?? 'Arah belum dapat ditampilkan'}</strong>
      {source ? <p className="teks-verbatim">{source}</p> : <p>Laporan belum mencantumkan arah abu.</p>}
    </div>
  </div>
}
