import maplibregl, { type Map as MlMap } from 'maplibre-gl'
import { useEffect } from 'react'
import type { VolcanoDetail } from '../../api/types'
import { ashDirection } from '../../lib/ashDirection'
import { formatWaktu } from '../../lib/time'

/** Panah simbolis di puncak; panjang panah tidak menyatakan jangkauan abu. */
export function useVonaDirection(map: MlMap | null, volcano: VolcanoDetail | null) {
  useEffect(() => {
    const vona = volcano?.vona_latest
    const direction = ashDirection(vona?.ash_direction)
    if (!map || !volcano || !vona || !direction) return
    const label = `Arah abu menurut VONA ${formatWaktu(vona.issued_at)}: ${vona.ash_direction}`
    const el = document.createElement('button')
    el.type = 'button'
    el.className = 'vona-marker'
    el.setAttribute('aria-label', label)
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    svg.setAttribute('viewBox', '0 0 32 32')
    svg.setAttribute('aria-hidden', 'true')
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path')
    path.setAttribute('d', 'M16 28V5 M6 15 16 5l10 10')
    path.setAttribute('fill', 'none')
    path.setAttribute('stroke', 'currentColor')
    path.setAttribute('stroke-width', '3')
    path.setAttribute('stroke-linecap', 'round')
    path.setAttribute('stroke-linejoin', 'round')
    svg.append(path)
    el.append(svg)
    const text = document.createElement('span')
    text.textContent = `VONA · ${direction.label}`
    el.append(text)
    const rotate = () => { svg.style.transform = `rotate(${direction.bearing - map.getBearing()}deg)` }
    rotate()
    map.on('rotate', rotate)
    const marker = new maplibregl.Marker({ element: el, offset: [52, -46] })
      .setLngLat([volcano.lng, volcano.lat])
      .setPopup(new maplibregl.Popup({ offset: 26 }).setText(label + '. Panah menunjukkan arah, bukan jangkauan abu.'))
      .addTo(map)
    return () => { map.off('rotate', rotate); marker.remove() }
  }, [map, volcano])
}
