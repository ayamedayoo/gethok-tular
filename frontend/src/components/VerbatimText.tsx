import { useId, useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { teksLaporan } from '../lib/teksLaporan'

/** Pemotongan hanya visual; isi sumber dipertahankan utuh. */
export function VerbatimText({
  text: asli,
  className = '',
}: {
  text: string
  className?: string
}) {
  const text = teksLaporan(asli)
  const [expanded, setExpanded] = useState(false)
  const id = useId()
  const collapsible = text.length > 130 || text.includes('\n')
  return (
    <div className={`verbatim-block ${className}`}>
      <p
        id={id}
        className={`teks-verbatim ${collapsible && !expanded ? 'line-clamp-2' : ''}`}
      >
        {text}
      </p>
      {collapsible && (
        <button
          type="button"
          className="text-action"
          aria-expanded={expanded}
          aria-controls={id}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? 'Tutup keterangan' : 'Selengkapnya'}
          <ChevronDown
            className={expanded ? 'rotate-180' : ''}
            aria-hidden="true"
          />
        </button>
      )}
    </div>
  )
}
