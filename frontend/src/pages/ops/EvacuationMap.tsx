import type { FeatureCollection, MultiPolygon, Polygon } from 'geojson'
import { MapPin } from 'lucide-react'
import maplibregl, { type LngLatBoundsLike, type Map as MlMap, type Marker } from 'maplibre-gl'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { EvacProgress } from '../../api/types'
import { MapView } from '../../components/map/MapView'
import { dusunKey } from './evacuation'

const CURRENT = '#ffae58'
const PREVIOUS = '#f5ebdb'

export function EvacuationMap({ progress, selected, onSelect, compact }: {
  progress: EvacProgress
  selected: string | null
  onSelect: (key: string) => void
  compact: boolean
}) {
  const [map, setMap] = useState<MlMap | null>(null)
  const { dusun, zones, episode } = progress
  const currentZone = zones?.current
  const points = useMemo(() => dusun.filter(({ lat, lng }) => Number.isFinite(lat) && Number.isFinite(lng)), [dusun])
  const bounds = useMemo(() => {
    const coordinates = currentZone?.type === 'Polygon' ? currentZone.coordinates.flat() : currentZone?.coordinates.flat(2)
    const extent = new maplibregl.LngLatBounds()
    coordinates?.forEach(([lng, lat]) => extent.extend([lng, lat]))
    points.forEach(({ lat, lng }) => extent.extend([lng, lat]))
    if (extent.isEmpty()) return undefined
    return [
      [extent.getWest() - 0.015, extent.getSouth() - 0.015],
      [extent.getEast() + 0.015, extent.getNorth() + 0.015],
    ] satisfies LngLatBoundsLike
  }, [points, currentZone])
  const markers = useRef(new Map<string, Marker>())

  useEffect(() => {
    if (!map || !map.getStyle() || !zones) return
    const current = 'zona-absensi'
    const data: FeatureCollection<Polygon | MultiPolygon> = {
      type: 'FeatureCollection',
      features: [
        { type: 'Feature', properties: { previous: false }, geometry: zones.current },
      ],
    }
    if (zones.previous) data.features.push({ type: 'Feature', properties: { previous: true }, geometry: zones.previous })
    map.addSource(current, { type: 'geojson', data })
    map.addLayer({ id: 'zona-absensi-isi', type: 'fill', source: current, filter: ['==', 'previous', false], paint: { 'fill-color': CURRENT, 'fill-opacity': 0.15 } })
    map.addLayer({ id: 'zona-absensi-baru', type: 'line', source: current, filter: ['==', 'previous', false], paint: { 'line-color': CURRENT, 'line-width': 2.5 } })
    map.addLayer({ id: 'zona-absensi-lama', type: 'line', source: current, filter: ['==', 'previous', true], paint: { 'line-color': PREVIOUS, 'line-width': 2, 'line-dasharray': [2, 2] } })
    return () => {
      if (!map.getStyle()) return
      for (const id of ['zona-absensi-lama', 'zona-absensi-baru', 'zona-absensi-isi']) {
        if (map.getLayer(id)) map.removeLayer(id)
      }
      if (map.getSource(current)) map.removeSource(current)
    }
  }, [map, zones])

  useEffect(() => {
    if (!map) return
    const current = markers.current
    for (const area of points) {
      const key = dusunKey(area)
      const button = document.createElement('button')
      button.type = 'button'
      button.className = `gt-dusun-marker ${area.is_new ? 'gt-dusun-marker-new' : ''}`
      button.dataset.label = area.name
      button.setAttribute('aria-label', `Tandai ${area.name} di peta`)
      button.addEventListener('click', () => onSelect(key))
      current.set(key, new maplibregl.Marker({ element: button }).setLngLat([area.lng, area.lat]).addTo(map))
    }
    return () => {
      current.forEach((marker) => marker.remove())
      current.clear()
    }
  }, [map, points, onSelect])

  useEffect(() => {
    markers.current.forEach((marker, key) => {
      marker.getElement().setAttribute('aria-pressed', String(key === selected))
    })
    const marker = selected && markers.current.get(selected)
    if (marker && map) map.jumpTo({ center: marker.getLngLat(), zoom: Math.max(map.getZoom(), 11.5) })
  }, [map, points, selected])

  if (!bounds) return null

  return (
    <MapView
      onMap={setMap}
      cooperative={compact}
      initialBounds={bounds}
      bottomPadding={compact ? 62 : 36}
      label={episode.simulated ? 'Peta simulasi zona dan dusun Merapi' : 'Peta zona dan dusun evakuasi'}
      className="min-h-[318px] rounded-panel border border-garis md:min-h-[388px]"
    >
      <div className="pointer-events-none absolute top-3 left-3 z-10 max-w-[calc(100%-160px)] rounded-kontrol bg-[#132c29] px-2.5 py-2 text-xs font-bold text-white">
        <span className="flex items-center gap-1.5"><MapPin className="size-3.5 shrink-0" aria-hidden="true" />{episode.volcano_name}</span>
        {episode.simulated && <span className="mt-0.5 block text-[10px] font-semibold text-[#ffd8dd]">Peta latihan</span>}
      </div>
      {zones && (
        <div className="pointer-events-none absolute bottom-16 left-3 z-10 flex flex-wrap gap-x-4 gap-y-1 rounded-kontrol bg-[#132c29] px-3 py-2 text-xs font-semibold text-white sm:bottom-9">
          {zones.previous && episode.previous_zone_label && (
            <span className="flex items-center gap-1.5"><span className="w-4 border-t-2 border-dashed" style={{ borderColor: PREVIOUS }} aria-hidden="true" />{episode.previous_zone_label} lama</span>
          )}
          <span className="flex items-center gap-1.5"><span className="w-4 border-t-2" style={{ borderColor: CURRENT }} aria-hidden="true" />{episode.zone_label} aktif</span>
        </div>
      )}
    </MapView>
  )
}
