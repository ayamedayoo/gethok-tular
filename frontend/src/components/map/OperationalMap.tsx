import maplibregl, { type Map as MlMap } from 'maplibre-gl'
import { useEffect, useState, useRef } from 'react'
import type { LineString } from 'geojson'
import type { HazardZone, RoadBlock } from '../../api/types'
import { MapView } from './MapView'

export type MapPoint = {
  name: string
  lat: number
  lng: number
  kind?: 'shelter' | 'village' | 'location' | 'report'
  warning?: boolean
}
export function OperationalMap({
  zones = [],
  points = [],
  route,
  blocks = [],
  onPoint,
  className = '',
}: {
  zones?: HazardZone[]
  points?: MapPoint[]
  route?: LineString
  /** Jalan putus: garis basal + tanda silang; putus-putus selama belum diverifikasi. */
  blocks?: RoadBlock[]
  onPoint?: (lat: number, lng: number) => void
  className?: string
}) {
  const fitted = useRef('')
  const [map, setMap] = useState<MlMap | null>(null)
  useEffect(() => {
    fitted.current = ''
  }, [map])
  useEffect(() => {
    if (!map) return
    const ids: string[] = []
    const markers: maplibregl.Marker[] = []
    for (const z of zones) {
      const id = `op-${z.id}`
      ids.push(id)
      map.addSource(id, {
        type: 'geojson',
        data: { type: 'Feature', properties: {}, geometry: z.geometry },
      })
      const before = map.getStyle().layers.find((l) => l.type === 'symbol')?.id
      map.addLayer(
        {
          id: id + '-fill',
          type: 'fill',
          source: id,
          paint: {
            'fill-color': z.kind === 'official_rek' ? '#171614' : '#7b3fc4',
            'fill-opacity': z.status === 'draf' ? 0.06 : 0.12,
          },
        },
        before,
      )
      map.addLayer(
        {
          id: id + '-line',
          type: 'line',
          source: id,
          paint: {
            'line-color': z.kind === 'official_rek' ? '#171614' : '#7b3fc4',
            'line-width': 2,
            'line-dasharray':
              z.status === 'draf' || z.kind === 'official_rek'
                ? [3, 2]
                : [1, 0],
          },
        },
        before,
      )
    }
    if (route) {
      ids.push('op-route')
      map.addSource('op-route', {
        type: 'geojson',
        data: { type: 'Feature', properties: {}, geometry: route },
      })
      map.addLayer({
        id: 'op-route-fill',
        source: 'op-route',
        type: 'line',
        paint: { 'line-color': '#fff', 'line-width': 8 },
      })
      map.addLayer({
        id: 'op-route-line',
        source: 'op-route',
        type: 'line',
        paint: { 'line-color': '#0b1a24', 'line-width': 5 },
      })
    }
    const shown = blocks.filter(
      (b) => b.geometry && (b.status === 'disetujui' || b.status === 'perlu_verifikasi'),
    )
    if (shown.length) {
      ids.push('op-blocks')
      map.addSource('op-blocks', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: shown.map((b) => ({
            type: 'Feature',
            properties: { pending: b.status === 'perlu_verifikasi' },
            geometry: b.geometry as LineString,
          })),
        },
      })
      map.addLayer({
        id: 'op-blocks-fill',
        source: 'op-blocks',
        type: 'line',
        paint: { 'line-color': '#fff', 'line-width': 9 },
      })
      map.addLayer({
        id: 'op-blocks-line',
        source: 'op-blocks',
        type: 'line',
        filter: ['!', ['get', 'pending']],
        paint: { 'line-color': '#171614', 'line-width': 5 },
      })
      map.addLayer({
        id: 'op-blocks-dash',
        source: 'op-blocks',
        type: 'line',
        filter: ['get', 'pending'],
        paint: { 'line-color': '#171614', 'line-width': 5, 'line-dasharray': [1, 0.8] },
      })
      for (const b of shown) {
        const c = (b.geometry as LineString).coordinates
        const [a, z] = [c[0], c[c.length - 1]]
        const el = document.createElement('div')
        el.className = `op-block ${b.status === 'perlu_verifikasi' ? 'pending' : ''}`
        el.setAttribute('aria-hidden', 'true')
        markers.push(
          new maplibregl.Marker({ element: el })
            .setLngLat([(a[0] + z[0]) / 2, (a[1] + z[1]) / 2])
            .addTo(map),
        )
      }
    }
    points.forEach((p) => {
      const el = document.createElement('div')
      el.className = `op-marker ${p.kind ?? 'village'} ${p.warning ? 'warning' : ''}`
      const label = document.createElement('span')
      label.textContent = p.name
      el.append(label)
      markers.push(
        new maplibregl.Marker({ element: el })
          .setLngLat([p.lng, p.lat])
          .addTo(map),
      )
    })
    const coordinates = [
      ...points.map((p) => [p.lng, p.lat]),
      ...(route?.coordinates ?? []),
      ...shown.flatMap((b) => (b.geometry as LineString).coordinates),
    ]
    const key = JSON.stringify(coordinates)
    if (coordinates.length && fitted.current !== key) {
      fitted.current = key
      const box = new maplibregl.LngLatBounds()
      coordinates.forEach((c) => box.extend([c[0], c[1]]))
      map.fitBounds(box, { padding: 70, maxZoom: 13, duration: 0 })
    } else if (!fitted.current) map.jumpTo({ center: [110.45, -7.6], zoom: 11 })
    return () => {
      markers.forEach((m) => m.remove())
      if (!map.getStyle()) return
      ids.reverse().forEach((id) => {
        for (const suffix of ['-dash', '-line', '-fill'])
          if (map.getLayer(id + suffix)) map.removeLayer(id + suffix)
        if (map.getSource(id)) map.removeSource(id)
      })
    }
  }, [map, zones, points, route, blocks])
  useEffect(() => {
    if (!map || !onPoint) return
    const click = (e: maplibregl.MapMouseEvent) =>
      onPoint(e.lngLat.lat, e.lngLat.lng)
    map.on('click', click)
    return () => {
      map.off('click', click)
    }
  }, [map, onPoint])
  return (
    <MapView
      className={`operation-map ${className}`}
      label="Peta kebencanaan dan koordinasi wilayah"
      onMap={setMap}
    />
  )
}
