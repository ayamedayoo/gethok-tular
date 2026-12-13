import maplibregl, { type Map as MlMap, type Marker } from 'maplibre-gl'
import { useEffect, useRef } from 'react'
import type { AlertSummary } from '../../api/types'
import { formatWaktu } from '../../lib/time'

/** Ikon garis (bentuk lucide Activity dan TrendingDown), digambar langsung karena penanda berupa DOM. */
const ICON: Record<'EQ' | 'GM', string> = {
  EQ: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  GM: '<polyline points="22 17 13.5 8.5 8.5 13.5 2 7"/><polyline points="16 17 22 17 22 11"/>',
}
const KIND: Record<'EQ' | 'GM', string> = { EQ: 'Gempa', GM: 'Gerakan tanah' }

const isEvent = (a: AlertSummary): a is AlertSummary & { source_type: 'EQ' | 'GM'; location: NonNullable<AlertSummary['location']> } =>
  (a.source_type === 'EQ' || a.source_type === 'GM') && a.location != null

function markerElement(a: AlertSummary & { source_type: 'EQ' | 'GM' }) {
  const el = document.createElement('button')
  el.type = 'button'
  el.className = `gt-event kind-${a.source_type}`
  el.setAttribute('aria-label', `${KIND[a.source_type]}: ${a.title}, ${formatWaktu(a.source_issued_at)}`)
  const dot = document.createElement('span')
  dot.className = 'gt-event-dot'
  dot.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[a.source_type]}</svg>`
  const papan = document.createElement('span')
  papan.className = 'gt-marker-papan'
  papan.textContent = `${KIND[a.source_type]} · ${formatWaktu(a.source_issued_at)}`
  el.append(dot, papan)
  return el
}

/**
 * Titik kejadian gempa/tsunami dan gerakan tanah dari kabar MAGMA, hanya untuk laporan yang
 * memuat koordinat. Bentuknya bulat supaya tidak tertukar dengan segitiga gunung api.
 */
export function useHazardEventMarkers(
  map: MlMap | null,
  alerts: AlertSummary[],
  onOpen: (id: string) => void,
) {
  const onOpenRef = useRef(onOpen)
  useEffect(() => {
    onOpenRef.current = onOpen
  })
  useEffect(() => {
    if (!map) return
    const markers: Marker[] = []
    for (const a of alerts.filter(isEvent).slice(0, 20)) {
      const el = markerElement(a)
      el.addEventListener('click', (e) => {
        e.stopPropagation()
        onOpenRef.current(a.id)
      })
      markers.push(new maplibregl.Marker({ element: el }).setLngLat([a.location.lng, a.location.lat]).addTo(map))
    }
    return () => markers.forEach((m) => m.remove())
  }, [map, alerts])
}
