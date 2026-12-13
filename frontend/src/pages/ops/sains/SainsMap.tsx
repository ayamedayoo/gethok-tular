import maplibregl, { type ExpressionSpecification, type Map as MlMap } from 'maplibre-gl'
import { useEffect, useState } from 'react'
import type { FeatureCollection } from 'geojson'
import { MapView } from '../../../components/map/MapView'
import { ABU_COLORS, MMI_COLORS } from './constants'



type Props = {
  label: string
  /** Poligon (jejak abu dengan properti `kelas`, atau area perubahan SAR). */
  polygons?: FeatureCollection | null
  /** Warna isi poligon; bawaan mengikuti kelas abu. */
  polygonColor?: ExpressionSpecification | string
  /** Garis (mis. alur sungai lahar) dengan warna dari ekspresi. */
  lines?: FeatureCollection | null
  lineColor?: ExpressionSpecification | string
  /** Titik kecamatan dengan properti `mmi` dan titik `jenis: episenter`. */
  points?: FeatureCollection | null
  /** Titik pusat gunung (lng, lat) untuk penanda. */
  summit?: { lng: number; lat: number; name: string } | null
  legend?: React.ReactNode
}

const SRC_POLY = 'sains-poly'
const SRC_PT = 'sains-pt'
const SRC_LINE = 'sains-line'

export function SainsMap({ label, polygons, polygonColor, lines, lineColor = '#0b7285', points, summit, legend }: Props) {
  const [map, setMap] = useState<MlMap | null>(null)

  useEffect(() => {
    if (!map) return
    const before = map.getStyle().layers.find((l) => l.type === 'symbol')?.id
    const box = new maplibregl.LngLatBounds()
    const markers: maplibregl.Marker[] = []
    const extend = (c: unknown): void => {
      if (Array.isArray(c) && typeof c[0] === 'number') box.extend([c[0], c[1] as number])
      else if (Array.isArray(c)) c.forEach(extend)
    }
    if (polygons?.features.length) {
      map.addSource(SRC_POLY, { type: 'geojson', data: polygons })
      const color: ExpressionSpecification | string = polygonColor ?? [
        'match',
        ['get', 'kelas'],
        'tebal',
        ABU_COLORS.tebal,
        'sedang',
        ABU_COLORS.sedang,
        ABU_COLORS.tipis,
      ]
      map.addLayer(
        { id: SRC_POLY + '-fill', type: 'fill', source: SRC_POLY, paint: { 'fill-color': color, 'fill-opacity': 0.55 } },
        before,
      )
      map.addLayer(
        {
          id: SRC_POLY + '-line',
          type: 'line',
          source: SRC_POLY,
          paint: { 'line-color': '#171614', 'line-width': 1.2, 'line-dasharray': [2, 1.5] },
        },
        before,
      )
      polygons.features.forEach((f) => f.geometry && 'coordinates' in f.geometry && extend(f.geometry.coordinates))
    }
    if (lines?.features.length) {
      map.addSource(SRC_LINE, { type: 'geojson', data: lines })
      map.addLayer({ id: SRC_LINE + '-halo', type: 'line', source: SRC_LINE, paint: { 'line-color': '#ffffff', 'line-width': 7 } }, before)
      map.addLayer({ id: SRC_LINE + '-line', type: 'line', source: SRC_LINE, paint: { 'line-color': lineColor, 'line-width': 4 } }, before)
      lines.features.forEach((f) => f.geometry && 'coordinates' in f.geometry && extend(f.geometry.coordinates))
    }
    if (points?.features.length) {
      map.addSource(SRC_PT, { type: 'geojson', data: points })
      const mmiColor = ['match', ['get', 'mmi'], ...MMI_COLORS.flatMap((c, i) => [i + 1, c]), '#e8eef3'] as unknown as ExpressionSpecification
      map.addLayer({
        id: SRC_PT + '-kec',
        type: 'circle',
        source: SRC_PT,
        filter: ['==', ['get', 'jenis'], 'kecamatan'],
        paint: {
          'circle-radius': 8,
          'circle-color': mmiColor,
          'circle-stroke-color': '#ffffff',
          'circle-stroke-width': 1.5,
        },
      })
      map.addLayer({
        id: SRC_PT + '-epi',
        type: 'circle',
        source: SRC_PT,
        filter: ['==', ['get', 'jenis'], 'episenter'],
        paint: { 'circle-radius': 11, 'circle-color': '#b0103f', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 3 },
      })
      points.features.forEach((f) => f.geometry && 'coordinates' in f.geometry && extend(f.geometry.coordinates))
    }
    if (summit) {
      const el = document.createElement('div')
      el.className = 'op-marker location'
      const span = document.createElement('span')
      span.textContent = summit.name
      el.append(span)
      markers.push(new maplibregl.Marker({ element: el }).setLngLat([summit.lng, summit.lat]).addTo(map))
      box.extend([summit.lng, summit.lat])
    }
    if (!box.isEmpty()) map.fitBounds(box, { padding: 50, maxZoom: 11, duration: 0 })
    else map.jumpTo({ center: [110.45, -7.6], zoom: 9 })
    return () => {
      markers.forEach((m) => m.remove())
      if (!map.getStyle()) return
      for (const id of [SRC_POLY + '-line', SRC_POLY + '-fill', SRC_PT + '-kec', SRC_PT + '-epi', SRC_LINE + '-halo', SRC_LINE + '-line'])
        if (map.getLayer(id)) map.removeLayer(id)
      for (const id of [SRC_POLY, SRC_PT, SRC_LINE]) if (map.getSource(id)) map.removeSource(id)
    }
  }, [map, polygons, polygonColor, lines, lineColor, points, summit])

  return (
    <MapView className="operation-map" label={label} onMap={setMap}>
      {legend && (
        <div className="absolute bottom-9 left-2 z-[2] max-w-[70%] rounded-kontrol bg-kertas/95 px-3 py-2 text-[12px] shadow-apung">
          {legend}
        </div>
      )}
    </MapView>
  )
}
