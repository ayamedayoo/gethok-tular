import type { Map as MlMap } from 'maplibre-gl'
import { Layers } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import type { Attribution, VolcanoDetail, VolcanoSummary } from '../../../api/types'
import { useZoneLayer, useWmsLayers } from '../../../components/map/layers'
import { INDONESIA } from '../../../components/map/bounds'
import { MapView } from '../../../components/map/MapView'
import { useVolcanoMarkers } from '../../../components/map/volcanoMarkers'
import { LEVEL_STYLE } from '../../../lib/levels'
import { formatTanggalZona } from '../../../lib/time'
import { currentMonthWib, type WmsLayerId, type YearMonth } from '../../../lib/wms'
import { LayerPanel } from './LayerPanel'

type Props = {
  volcanoes: VolcanoSummary[]
  selectedCode: string | null
  detail: VolcanoDetail | null
  onSelect: (code: string) => void
  attribution: Attribution | null
  /** Tata letak HP: peta di tengah halaman, lebih pendek, gestur kooperatif. */
  compact: boolean
  selection?: VolcanoSummary
  className?: string
}

/** Lapisan yang menyala di halaman gunung (PRD F26). Tile tetap hanya diminta di zoom ≥ 8. */
const DEFAULT_LAYERS: WmsLayerId[] = ['ga_rek', 'KRB_GA_2023_KSP']

function bounds(geometry: NonNullable<VolcanoDetail['official_zone_geometry']>): [[number, number], [number, number]] {
  const rings = geometry.type === 'Polygon' ? geometry.coordinates : geometry.coordinates.flat()
  const xs = rings.flatMap((ring) => ring.map((p) => p[0]))
  const ys = rings.flatMap((ring) => ring.map((p) => p[1]))
  return [
    [Math.min(...xs), Math.min(...ys)],
    [Math.max(...xs), Math.max(...ys)],
  ]
}

export function VolcanoMap({ volcanoes, selectedCode, detail, onSelect, attribution, compact, selection, className = '' }: Props) {
  const [map, setMap] = useState<MlMap | null>(null)
  const [zoom, setZoom] = useState(0)
  const [panelOpen, setPanelOpen] = useState(false)
  const [active, setActive] = useState<WmsLayerId[]>(DEFAULT_LAYERS)
  const [thisMonth] = useState(currentMonthWib)
  const [month, setMonth] = useState<YearMonth>(thisMonth)
  const [wmsFailed, setWmsFailed] = useState(false)
  const layerButton = useRef<HTMLButtonElement>(null)

  const geometry = detail?.code === selectedCode ? detail.official_zone_geometry : null
  const selected = selection ?? volcanoes.find((v) => v.code === selectedCode)
  const zoneColor = selected?.level ? LEVEL_STYLE[selected.level].hex : '#dbdde2'

  useVolcanoMarkers(map, volcanoes, selectedCode, onSelect)
  useZoneLayer(map, geometry, zoneColor)
  useWmsLayers(map, active, month)

  useEffect(() => {
    if (!map) return
    const update = () => setZoom(map.getZoom())
    // Tile WMS yang gagal (server PVMBG sibuk atau diblokir) dicatat supaya panel bisa menjelaskan.
    const onError = (e: { sourceId?: string }) => {
      if (e.sourceId?.startsWith('wms-')) setWmsFailed(true)
    }
    map.on('zoomend', update)
    map.on('error', onError)
    return () => {
      map.off('zoomend', update)
      map.off('error', onError)
    }
  }, [map])

  // Kamera: ke zona resmi kalau ada, ke puncak kalau belum, kembali ke Indonesia kalau tidak ada pilihan.
  const hadSelection = useRef(false)
  useEffect(() => {
    if (!map) return
    const padding = compact ? 28 : 72
    if (geometry) {
      map.fitBounds(bounds(geometry), { padding, maxZoom: 12.5, duration: 0 })
      hadSelection.current = true
    } else if (selected) {
      map.jumpTo({ center: [selected.lng, selected.lat], zoom: 10.5 })
      hadSelection.current = true
    } else if (hadSelection.current) {
      map.fitBounds(INDONESIA, { padding: 24, duration: 0 })
      hadSelection.current = false
    }
  }, [map, geometry, selected, compact])

  const toggle = useCallback(
    (id: WmsLayerId) => setActive((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id])),
    [],
  )
  const closePanel = useCallback(() => {
    setPanelOpen(false)
    layerButton.current?.focus()
  }, [])

  const zoneDate = detail?.official_zone?.TIM

  return (
    <MapView
      onMap={setMap}
      cooperative={compact}
      label="Peta gunung api Indonesia dengan penanda level"
      className={className}
    >
      <button
        ref={layerButton}
        type="button"
        aria-expanded={panelOpen}
        onClick={() => setPanelOpen((o) => !o)}
        aria-label="Lapisan peta dan legenda"
        title="Lapisan peta dan legenda"
        className="gt-layer-button gt-map-button absolute top-17 right-3 z-10 sm:right-4"
      >
        <Layers className="size-4" aria-hidden="true" />
        <span className="hidden sm:inline">Lapisan</span>
      </button>

      {panelOpen && (
        <LayerPanel
          active={active}
          onToggle={toggle}
          month={month}
          currentMonth={thisMonth}
          onMonthFallback={setMonth}
          zoom={map ? zoom || map.getZoom() : 0}
          failed={wmsFailed}
          onClose={closePanel}
        />
      )}

      {geometry && zoneDate && (
        <p className="pointer-events-none absolute bottom-16 left-3 z-10 flex max-w-[calc(100%-24px)] items-center gap-2 rounded-kontrol bg-kertas/95 px-3 py-2 text-xs font-semibold shadow-apung sm:bottom-10">
          <span className="w-5 shrink-0 border-t-2 border-dashed" style={{ borderColor: zoneColor }} aria-hidden="true" />
          Zona Rekomendasi PVMBG per {formatTanggalZona(zoneDate)}
        </p>
      )}
      {attribution?.stale && <span className="sr-only">Data peta mungkin kedaluwarsa.</span>}
    </MapView>
  )
}
