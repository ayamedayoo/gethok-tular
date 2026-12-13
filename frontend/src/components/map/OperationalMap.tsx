import maplibregl, { type Map as MlMap } from 'maplibre-gl'
import { useEffect, useState, useRef } from 'react'
import type { LineString } from 'geojson'
import type { HazardZone, RoadBlock } from '../../api/types'
import { MapView } from './MapView'
import { ZONE_COLOR } from './colors'

export type MapPoint = {
  name: string
  lat: number
  lng: number
  kind?: 'shelter' | 'village' | 'location' | 'report' | 'vehicle'
  warning?: boolean
  detail?: string
  href?: string
}
export function OperationalMap({
  zones = [],
  points = [],
  route,
  blocks = [],
  lines = [],
  onPoint,
  sketch,
  className = '',
}: {
  zones?: HazardZone[]
  points?: MapPoint[]
  route?: LineString
  /** Jalan putus: garis basal + tanda silang; putus-putus selama belum diverifikasi. */
  blocks?: RoadBlock[]
  /** Ruas yang disorot (mis. ruas terpadat hasil gladi); `strength` 0–1 menentukan tebal garis. */
  lines?: { id: string; geometry: LineString; label?: string; strength?: number }[]
  onPoint?: (lat: number, lng: number) => void
  /** Titik sudut [lng, lat] zona yang sedang digambar; tidak memengaruhi bingkai peta. */
  sketch?: [number, number][]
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
            'fill-color': z.kind === 'official_rek' ? ZONE_COLOR : '#7b3fc4',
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
            'line-color': z.kind === 'official_rek' ? ZONE_COLOR : '#7b3fc4',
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
        paint: { 'line-color': '#202835', 'line-width': 5 },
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
        const el = document.createElement('button')
        el.type = 'button'
        el.className = `op-block ${b.status === 'perlu_verifikasi' ? 'pending' : ''}`
        const status = b.status === 'perlu_verifikasi' ? 'Perlu verifikasi' : 'Penutupan disetujui'
        el.setAttribute('aria-label', `Jalan putus · ${status}`)
        markers.push(
          new maplibregl.Marker({ element: el })
            .setLngLat([(a[0] + z[0]) / 2, (a[1] + z[1]) / 2])
            .setPopup(new maplibregl.Popup({ offset: 18 }).setText(`${status}. ${b.note ?? 'Jalan putus'}`))
            .addTo(map),
        )
      }
    }
    if (lines.length) {
      ids.push('op-lines')
      map.addSource('op-lines', {
        type: 'geojson',
        data: {
          type: 'FeatureCollection',
          features: lines.map((l) => ({
            type: 'Feature',
            properties: { w: 4 + 6 * Math.max(0, Math.min(1, l.strength ?? 0.5)) },
            geometry: l.geometry,
          })),
        },
      })
      map.addLayer({
        id: 'op-lines-fill',
        source: 'op-lines',
        type: 'line',
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': '#fff', 'line-width': ['+', ['get', 'w'], 4] },
      })
      map.addLayer({
        id: 'op-lines-line',
        source: 'op-lines',
        type: 'line',
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': '#0b7285', 'line-width': ['get', 'w'] },
      })
      for (const l of lines) {
        if (!l.label) continue
        const c = l.geometry.coordinates[Math.floor(l.geometry.coordinates.length / 2)]
        const el = document.createElement('div')
        el.className = 'op-line-label'
        el.textContent = l.label
        markers.push(new maplibregl.Marker({ element: el }).setLngLat([c[0], c[1]]).addTo(map))
      }
    }
    points.forEach((p) => {
      if (!Number.isFinite(p.lat) || !Number.isFinite(p.lng)) return
      const el = document.createElement('button')
      el.type = 'button'
      el.className = `op-marker ${p.kind ?? 'village'} ${p.warning ? 'warning' : ''}`
      el.setAttribute('aria-label', `${p.name}${p.detail ? ' · ' + p.detail : ''}. Lihat rincian`)
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
      svg.setAttribute('viewBox', '0 0 24 24')
      svg.setAttribute('fill', 'none')
      svg.setAttribute('stroke', 'currentColor')
      svg.setAttribute('stroke-width', '1.8')
      svg.setAttribute('stroke-linecap', 'round')
      svg.setAttribute('stroke-linejoin', 'round')
      svg.setAttribute('aria-hidden', 'true')
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path')
      path.setAttribute('d', p.kind === 'vehicle'
        ? 'M3 5h11v12H3z M14 9h4l3 4v4h-7 M6 17a2 2 0 1 0 0 4 2 2 0 0 0 0-4 M17 17a2 2 0 1 0 0 4 2 2 0 0 0 0-4'
        : p.kind === 'report' ? 'M12 3 2 21h20L12 3z M12 9v5 M12 17v1'
        : p.kind === 'shelter' ? 'M3 10 12 3l9 7v11H3z M9 21v-8h6v8'
        : 'M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7z M12 6a3 3 0 1 0 0 6 3 3 0 0 0 0-6')
      svg.append(path)
      el.append(svg)
      const label = document.createElement('span')
      label.textContent = p.name
      el.append(label)
      const content = document.createElement('div')
      content.className = 'operation-popup'
      const title = document.createElement('strong')
      title.textContent = p.name
      content.append(title)
      if (p.detail) {
        const detail = document.createElement('p')
        detail.textContent = p.detail
        content.append(detail)
      }
      if (p.href) {
        const link = document.createElement('a')
        link.href = import.meta.env.BASE_URL.replace(/\/$/, '') + p.href
        link.textContent = 'Buka rincian →'
        content.append(link)
      }
      markers.push(
        new maplibregl.Marker({ element: el })
          .setLngLat([p.lng, p.lat])
          .setPopup(new maplibregl.Popup({ offset: 22 }).setDOMContent(content))
          .addTo(map),
      )
    })
    const coordinates = [
      ...points.map((p) => [p.lng, p.lat]),
      ...(route?.coordinates ?? []),
      ...shown.flatMap((b) => (b.geometry as LineString).coordinates),
      ...lines.flatMap((l) => l.geometry.coordinates),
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
  }, [map, zones, points, route, blocks, lines])
  useEffect(() => {
    if (!map || !sketch) return
    const ring = sketch.length > 2 ? [...sketch, sketch[0]] : sketch
    map.addSource('op-sketch', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: [
          ...(sketch.length > 2
            ? [{ type: 'Feature' as const, properties: {}, geometry: { type: 'Polygon' as const, coordinates: [ring] } }]
            : []),
          ...(sketch.length > 1
            ? [{ type: 'Feature' as const, properties: {}, geometry: { type: 'LineString' as const, coordinates: ring } }]
            : []),
          ...sketch.map((c) => ({
            type: 'Feature' as const,
            properties: {},
            geometry: { type: 'Point' as const, coordinates: c },
          })),
        ],
      },
    })
    map.addLayer({
      id: 'op-sketch-fill',
      type: 'fill',
      source: 'op-sketch',
      filter: ['==', ['geometry-type'], 'Polygon'],
      paint: { 'fill-color': '#7b3fc4', 'fill-opacity': 0.15 },
    })
    map.addLayer({
      id: 'op-sketch-line',
      type: 'line',
      source: 'op-sketch',
      filter: ['==', ['geometry-type'], 'LineString'],
      paint: { 'line-color': '#7b3fc4', 'line-width': 2, 'line-dasharray': [2, 1.5] },
    })
    map.addLayer({
      id: 'op-sketch-dot',
      type: 'circle',
      source: 'op-sketch',
      filter: ['==', ['geometry-type'], 'Point'],
      paint: {
        'circle-radius': 5,
        'circle-color': '#fff',
        'circle-stroke-color': '#7b3fc4',
        'circle-stroke-width': 2,
      },
    })
    const canvas = map.getCanvas()
    canvas.style.cursor = 'crosshair'
    return () => {
      canvas.style.cursor = ''
      if (!map.getStyle()) return
      for (const id of ['op-sketch-dot', 'op-sketch-line', 'op-sketch-fill'])
        if (map.getLayer(id)) map.removeLayer(id)
      if (map.getSource('op-sketch')) map.removeSource('op-sketch')
    }
  }, [map, sketch])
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
