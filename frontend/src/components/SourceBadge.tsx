import { Clock3, FlaskConical } from 'lucide-react'
import { DISCLAIMER, SOURCE_NAME } from '../api/config'
import type { Attribution } from '../api/types'
import { formatRelatif, formatWaktu } from '../lib/time'

type Props = {
  attribution: Attribution | null | undefined
  /** Waktu terbit item yang ditampilkan (mis. VAR), menggantikan source_updated_at. */
  issuedAt?: string | null
  issuedLabel?: string
  simulated?: boolean
  /** "block" untuk kaki panel, "overlay" untuk di atas peta. */
  variant?: 'block' | 'overlay'
  className?: string
}

/**
 * Atribusi wajib untuk setiap tampilan data bencana (Ketentuan Teknis 8.1, PRD R9 dan R12):
 * sumber, waktu terbit/diperbarui, keterangan bukan kanal resmi, dan tanda data kedaluwarsa.
 */
export function SourceBadge({
  attribution,
  issuedAt,
  issuedLabel = 'Diterbitkan',
  simulated = false,
  variant = 'block',
  className = '',
}: Props) {
  const frame =
    variant === 'overlay'
      ? 'rounded-kontrol bg-kertas/95 px-3 py-2 shadow-apung'
      : 'border-t border-garis pt-3'

  if (simulated) {
    return (
      <div
        role="note"
        className={`${frame} text-[12.5px] leading-snug text-sim ${className}`}
      >
        <p className="flex items-center gap-1.5 font-semibold">
          <FlaskConical className="size-3.5 shrink-0" aria-hidden="true" />
          Skenario simulasi Gethok Tular, bukan data MAGMA
        </p>
        <p className="mt-0.5">Hanya untuk latihan. {DISCLAIMER}</p>
      </div>
    )
  }

  const updated = issuedAt ?? attribution?.source_updated_at ?? null
  const fetched = attribution?.fetched_at ?? null
  const stale = attribution?.stale ?? false

  return (
    <div
      role={stale ? 'status' : 'note'}
      className={`${frame} text-[12.5px] leading-snug text-batu ${stale ? 'rounded-kontrol border-t-0 bg-basi-muda px-3 py-2 text-basi' : ''} ${className}`}
    >
      {stale && (
        <p className="mb-1 flex items-center gap-1.5 font-semibold">
          <Clock3 className="size-3.5 shrink-0" aria-hidden="true" />
          Data mungkin kedaluwarsa, terakhir diperbarui{' '}
          {fetched ? formatWaktu(fetched) : 'tidak diketahui'}
        </p>
      )}
      <p>
        {attribution?.example ? 'Data contoh Gethok Tular · Rujukan: ' : 'Sumber: '}
        <span className="font-semibold text-basal">
          {attribution?.source ?? SOURCE_NAME}
        </span>
      </p>
      {updated && (
        <p className="tabular">
          {issuedLabel} {formatWaktu(updated)}
          {fetched && !stale && (
            <span> (diambil {formatRelatif(fetched)})</span>
          )}
        </p>
      )}
      {!updated && (
        <p className="tabular">
          {fetched ? `Diambil ${formatWaktu(fetched)}. ` : ''}Waktu terbit
          sumber belum tersedia.
        </p>
      )}
      <p>{attribution?.disclaimer ?? DISCLAIMER}</p>
    </div>
  )
}
