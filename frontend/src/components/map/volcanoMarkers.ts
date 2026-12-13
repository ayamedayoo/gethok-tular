import maplibregl, { type Map as MlMap, type Marker } from 'maplibre-gl'
import { useEffect, useRef } from 'react'
import type { VolcanoSummary } from '../../api/types'
import { ROMAWI } from '../../lib/levels'

function markerElement(v: VolcanoSummary) {
  const el = document.createElement('button')
  el.type = 'button'
  el.className = 'gt-marker'
  el.dataset.level = String(v.level ?? 0)
  el.setAttribute('aria-label', `${v.name}, ${v.level_text}`)

  const papan = document.createElement('span')
  papan.className = 'gt-marker-papan'
  const angka = document.createElement('span')
  angka.textContent = v.level ? ROMAWI[v.level] : '?'
  const nama = document.createElement('span')
  nama.className = 'gt-marker-nama'
  nama.textContent = v.name
  papan.append(angka, nama)

  const tiang = document.createElement('span')
  tiang.className = 'gt-marker-tiang'
  el.append(papan, tiang)
  return el
}

/**
 * Penanda tiap gunung sebagai tombol HTML (bisa difokus dengan keyboard), warnanya dari angka
 * level API. Gunung berlevel lebih tinggi selalu digambar di atas yang lebih rendah.
 */
export function useVolcanoMarkers(
  map: MlMap | null,
  volcanoes: VolcanoSummary[],
  selectedCode: string | null,
  onSelect: (code: string) => void,
) {
  const markers = useRef(new Map<string, { marker: Marker; el: HTMLButtonElement; level: number }>())
  const onSelectRef = useRef(onSelect)

  useEffect(() => {
    onSelectRef.current = onSelect
  })

  useEffect(() => {
    if (!map) return
    const current = markers.current
    for (const v of volcanoes) {
      const el = markerElement(v)
      const level = v.level ?? 0
      el.style.zIndex = String(level * 10)
      el.addEventListener('click', (e) => {
        e.stopPropagation()
        onSelectRef.current(v.code)
      })
      const marker = new maplibregl.Marker({ element: el, anchor: 'bottom-left' }).setLngLat([v.lng, v.lat]).addTo(map)
      current.set(v.code, { marker, el, level })
    }
    return () => {
      current.forEach(({ marker }) => marker.remove())
      current.clear()
    }
  }, [map, volcanoes])

  useEffect(() => {
    markers.current.forEach(({ el, level }, code) => {
      const on = code === selectedCode
      el.setAttribute('aria-current', on ? 'true' : 'false')
      el.style.zIndex = String(on ? 100 : level * 10)
    })
  }, [selectedCode, volcanoes, map])
}
