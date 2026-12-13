import type { MultiPolygon, Polygon } from 'geojson'
import type {
  GeoJSONSource,
  Map as MlMap,
  RasterSourceSpecification,
} from 'maplibre-gl'
import { useEffect } from 'react'
import { API_MODE } from '../../api/config'
import {
  qualifiedLayer,
  WMS_ATTRIBUTION,
  WMS_LAYERS,
  WMS_MAX_ZOOM,
  WMS_MIN_ZOOM,
  wmsTileUrl,
  type WmsLayerId,
  type YearMonth,
} from '../../lib/wms'
import { lewatProtokolWms, pasangProtokolWms } from './wmsBasi'

const ZONE_SOURCE = 'zona-resmi'
const ZONE_FILL = 'zona-resmi-isi'
const ZONE_LINE = 'zona-resmi-garis'

/** Lapisan data disisipkan di bawah label nama tempat, supaya nama desa tetap terbaca. */
function firstLabelLayer(map: MlMap) {
  return map.getStyle().layers.find((l) => l.type === 'symbol')?.id
}

/** Poligon Zona Rekomendasi resmi (dari backend) digambar dengan garis putus-putus warna level. */
export function useZoneLayer(
  map: MlMap | null,
  geometry: Polygon | MultiPolygon | null,
  color: string,
) {
  useEffect(() => {
    if (!map || !geometry) return
    const data = { type: 'Feature' as const, properties: {}, geometry }
    const existing = map.getSource(ZONE_SOURCE) as GeoJSONSource | undefined
    if (existing) {
      existing.setData(data)
    } else {
      map.addSource(ZONE_SOURCE, { type: 'geojson', data })
      const before = firstLabelLayer(map)
      map.addLayer(
        {
          id: ZONE_FILL,
          type: 'fill',
          source: ZONE_SOURCE,
          paint: { 'fill-color': color, 'fill-opacity': 0.14 },
        },
        before,
      )
      map.addLayer(
        {
          id: ZONE_LINE,
          type: 'line',
          source: ZONE_SOURCE,
          paint: {
            'line-color': color,
            'line-width': 2.5,
            'line-dasharray': [2.2, 1.4],
          },
        },
        before,
      )
    }
    map.setPaintProperty(ZONE_FILL, 'fill-color', color)
    map.setPaintProperty(ZONE_LINE, 'line-color', color)

    return () => {
      if (!map.getStyle()) return
      if (map.getLayer(ZONE_LINE)) map.removeLayer(ZONE_LINE)
      if (map.getLayer(ZONE_FILL)) map.removeLayer(ZONE_FILL)
      if (map.getSource(ZONE_SOURCE)) map.removeSource(ZONE_SOURCE)
    }
  }, [map, geometry, color])
}

const wmsId = (id: WmsLayerId) => `wms-${id}`

/**
 * Lapisan WMS resmi PVMBG (F26). Tile hanya diminta saat layer aktif dan zoom 8–15;
 * tidak ada prefetch, dan browser menyimpan tile di cache-nya sendiri.
 */
export function useWmsLayers(
  map: MlMap | null,
  active: WmsLayerId[],
  month: YearMonth,
) {
  useEffect(() => {
    if (!map || !navigator.onLine) return
    // Mode live: tile lewat proksi backend, diperiksa apakah berasal dari cache lama.
    const live = API_MODE === 'live'
    if (live) pasangProtokolWms()
    for (const def of WMS_LAYERS) {
      const id = wmsId(def.id)
      const on = active.includes(def.id)
      const mentah = wmsTileUrl(qualifiedLayer(def.id, month))
      const url = live ? lewatProtokolWms(mentah) : mentah
      const src = map.getSource(id) as
        (RasterSourceSpecification & { tiles?: string[] }) | undefined
      const stale = src && src.tiles?.[0] !== url

      if ((!on || stale) && map.getLayer(id)) map.removeLayer(id)
      if ((!on || stale) && map.getSource(id)) map.removeSource(id)
      if (!on || map.getLayer(id)) continue

      map.addSource(id, {
        type: 'raster',
        tiles: [url],
        tileSize: 256,
        minzoom: WMS_MIN_ZOOM,
        maxzoom: WMS_MAX_ZOOM,
        attribution: WMS_ATTRIBUTION,
      })
      const before = map.getLayer(ZONE_FILL) ? ZONE_FILL : firstLabelLayer(map)
      map.addLayer(
        {
          id,
          type: 'raster',
          source: id,
          minzoom: WMS_MIN_ZOOM,
          maxzoom: WMS_MAX_ZOOM + 0.01,
          paint: { 'raster-opacity': 0.72, 'raster-fade-duration': 150 },
        },
        before,
      )
    }
  }, [map, active, month])
}
