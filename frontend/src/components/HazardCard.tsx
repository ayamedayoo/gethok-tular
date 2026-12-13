import {
  Activity,
  Cloud,
  Flame,
  Info,
  Mountain,
  TrendingDown,
  Waves,
  Wind,
} from 'lucide-react'
import {
  movementLevel,
  mmiRange,
  MMI_LABELS,
  sourceThreats,
} from '../lib/hazard'
import { VerbatimText } from './VerbatimText'

type Kind = 'volcano' | 'ground' | 'earthquake' | 'tsunami'
const ICONS = {
  volcano: Mountain,
  ground: TrendingDown,
  earthquake: Activity,
  tsunami: Waves,
}
const NAMES = {
  volcano: 'Gunung api',
  ground: 'Gerakan tanah',
  earthquake: 'Gempa bumi',
  tsunami: 'Tsunami',
}

export function HazardCard({
  kind,
  text,
}: {
  kind: Kind
  text: string | null | undefined
}) {
  const Icon = ICONS[kind]
  const ground = kind === 'ground' ? movementLevel(text) : null
  const mmi = kind === 'earthquake' ? mmiRange(text) : null
  const threats = kind === 'volcano' && text ? sourceThreats(text) : []
  return (
    <section
      className={`hazard-card hazard-${kind} ${!text ? 'hazard-unavailable' : ''}`}
    >
      <header>
        <span className="category-tile">
          <Icon aria-hidden="true" />
        </span>
        <h3>{NAMES[kind]}</h3>
        {ground != null ? (
          <strong>{text}</strong>
        ) : mmi ? (
          <strong className="text-teal-tua">{mmi.label}</strong>
        ) : threats.length ? (
          <span className="neutral-chip">{threats.length} ancaman</span>
        ) : null}
      </header>
      {threats.length > 0 && (
        <div className="threat-chips">
          {threats.map(({ key, text: label }) => {
            const Threat =
              key === 'awan panas'
                ? Cloud
                : key === 'aliran lava'
                  ? Flame
                  : key === 'gas beracun'
                    ? Wind
                    : Mountain
            return (
              <span key={key}>
                <Threat aria-hidden="true" />
                {label}
              </span>
            )
          })}
        </div>
      )}
      {ground != null && (
        <div
          className="ground-meter"
          role="img"
          aria-label={`Gerakan tanah: ${text}, sesuai sumber`}
        >
          {['Rendah', 'Menengah', 'Tinggi'].map((label, i) => (
            <div key={label} data-active={i === ground}>
              <span />
              <small>{label}</small>
            </div>
          ))}
        </div>
      )}
      {mmi && (
        <div
          className="mmi-scale"
          role="img"
          aria-label={`Skala intensitas pada sumber: ${mmi.label}`}
        >
          {MMI_LABELS.map((label, i) => (
            <span
              key={label}
              data-active={i + 1 >= mmi.min && i + 1 <= mmi.max}
            >
              {i + 1 >= mmi.min && i + 1 <= mmi.max ? label : ''}
            </span>
          ))}
        </div>
      )}
      {text ? (
        ground == null ? (
          <VerbatimText text={text} />
        ) : null
      ) : (
        <p className="hazard-no-data">
          <Info aria-hidden="true" />
          Tidak ada informasi pada titik ini.
        </p>
      )}
    </section>
  )
}
