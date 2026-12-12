import {
  Activity,
  Cloud,
  FileText,
  Mountain,
  TrendingDown,
  Waves,
} from 'lucide-react'
import type { AlertType } from '../api/types'

import { ALERT_LABELS } from '../lib/alerts'
const ICONS = {
  VAR: Mountain,
  VEN: Mountain,
  VONA: Cloud,
  EQ: Activity,
  GM: TrendingDown,
  LAPSUS: FileText,
}
export function AlertKind({
  type,
  iconOnly = false,
}: {
  type: AlertType
  iconOnly?: boolean
}) {
  const Icon = ICONS[type] ?? Waves
  return (
    <span className={`alert-kind kind-${type}`}>
      <span className="category-tile">
        <Icon aria-hidden="true" />
      </span>
      {!iconOnly && <span>{ALERT_LABELS[type]}</span>}
    </span>
  )
}
