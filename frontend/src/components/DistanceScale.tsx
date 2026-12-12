import type { CSSProperties } from 'react'

export function DistanceScale({
  distance,
  radius,
  working = false,
}: {
  distance: number
  radius: number | null
  working?: boolean
}) {
  const required = Math.max(7, distance + 1, radius ?? 0)
  const magnitude = 10 ** Math.floor(Math.log10(required / 7))
  const ratio = required / 7 / magnitude
  const step =
    (ratio <= 1 ? 1 : ratio <= 2 ? 2 : ratio <= 5 ? 5 : 10) * magnitude
  const max = Math.ceil(required / step) * step
  const position = Math.min(100, Math.max(0, (distance / max) * 100))
  const labels = Array.from(
    { length: Math.round(max / step) + 1 },
    (_, i) => i * step,
  )
  return (
    <div
      className={`distance-scale ${working ? 'distance-working' : ''}`}
      role="img"
      aria-label={`Jarak ${distance.toFixed(1)} km dari puncak${radius == null ? '' : `, ${working ? 'zona kerja' : 'radius zona'} ${radius} km`}`}
      style={
        {
          '--point': `${position}%`,
          '--zone': `${Math.min(100, ((radius ?? 0) / max) * 100)}%`,
        } as CSSProperties
      }
    >
      <div className="distance-labels">
        <span>Puncak</span>
        <span>Jarak dari puncak</span>
      </div>
      <div className="distance-track">
        <span className="distance-zone" />
        {radius != null && <span className="distance-boundary" />}
        <span
          className="distance-point"
          data-edge={
            position < 12 ? 'start' : position > 88 ? 'end' : undefined
          }
        >
          <b>Kamu</b>
        </span>
      </div>
      <div className="distance-ticks">
        {labels.map((n) => (
          <span key={n}>
            {n.toLocaleString('id-ID', { maximumFractionDigits: 1 })}
            {n === max ? ' km' : ''}
          </span>
        ))}
      </div>
      {radius != null && (
        <p className="distance-caption">
          {working ? 'Zona kerja operator' : 'Radius zona tersedia'} · {radius}{' '}
          km
        </p>
      )}
    </div>
  )
}
