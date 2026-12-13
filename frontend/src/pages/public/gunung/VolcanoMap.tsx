import type { Map as MlMap } from 'maplibre-gl'
import { Layers } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router'
import { API_MODE } from '../../../api/config'
import { useData } from '../../../api/operations'
import type {
  AlertSummary,
  Attribution,
  VolcanoDetail,
  VolcanoSummary,
} from '../../../api/types'
import { useHazardEventMarkers } from '../../../components/map/hazardMarkers'
import { useZoneLayer, useWmsLayers } from '../../../components/map/layers'
import { ZONE_COLOR } from '../../../components/map/colors'
import { INDONESIA } from '../../../components/map/bounds'
import { MapView } from '../../../components/map/MapView'
import { useVolcanoMarkers } from '../../../components/map/volcanoMarkers'
import { useVonaDirection } from '../../../components/map/vonaDirection'
import { SourceBadge } from '../../../components/SourceBadge'
import { formatTanggalZona, formatWaktu } from '../../../lib/time'
import { prefersReducedMotion } from '../../../lib/useMediaQuery'
import {
  currentMonthWib,
  type WmsLayerId,
  type YearMonth,
} from '../../../lib/wms'
import { saatTileBasi } from '../../../components/map/wmsBasi'
import { LayerPanel } from './LayerPanel'

type Props = {
  volcanoes: VolcanoSummary[]
  selectedCode: string | null
  detail: VolcanoDetail | null
  onSelect: (code: string) => void
  attribution: Attribution | null
  simulated: boolean
  /** Tata letak HP: peta di tengah halaman, lebih pendek, gestur kooperatif. */
  compact: boolean
  className?: string
}

const EMPTY: AlertSummary[] = []

const nationalPadding = (compact: boolean) =>
  compact
    ? { top: 64, bottom: 118, left: 12, right: 12 }
    : { top: 60, bottom: 84, left: 40, right: 40 }

/** Lapisan yang menyala di halaman gunung (PRD F26). Tile tetap hanya diminta di zoom ≥ 8. */
const DEFAULT_LAYERS: WmsLayerId[] = ['ga_rek', 'KRB_GA_2023_KSP']
const NO_LAYERS: WmsLayerId[] = []

function bounds(
  geometry: NonNullable<VolcanoDetail['official_zone_geometry']>,
): [[number, number], [number, number]] {
  const rings =
    geometry.type === 'Polygon'
      ? geometry.coordinates
      : geometry.coordinates.flat()
  const xs = rings.flatMap((ring) => ring.map((p) => p[0]))
  const ys = rings.flatMap((ring) => ring.map((p) => p[1]))
  return [
    [Math.min(...xs), Math.min(...ys)],
    [Math.max(...xs), Math.max(...ys)],
  ]
}

export function VolcanoMap({
  volcanoes,
  selectedCode,
  detail,
  onSelect,
  attribution,
  simulated,
  compact,
  className = '',
}: Props) {
  const [map, setMap] = useState<MlMap | null>(null)
  const [zoom, setZoom] = useState(0)
  const [panelOpen, setPanelOpen] = useState(false)
  const [active, setActive] = useState<WmsLayerId[]>(DEFAULT_LAYERS)
  const [thisMonth] = useState(currentMonthWib)
  const [month, setMonth] = useState<YearMonth>(thisMonth)
  const [wmsFailed, setWmsFailed] = useState(false)
  const [wmsBasi, setWmsBasi] = useState<string | null>(null)
  useEffect(() => saatTileBasi((diambil) => {
    setWmsBasi((sebelumnya) => sebelumnya && (!diambil || sebelumnya < diambil) ? sebelumnya : diambil)
  }), [])
  const layerButton = useRef<HTMLButtonElement>(null)
  const showWms = API_MODE === 'live' && !simulated

  const geometry =
    detail?.code === selectedCode ? detail.official_zone_geometry : null
  const selected = volcanoes.find((v) => v.code === selectedCode) ?? null

  useVolcanoMarkers(map, volcanoes, selectedCode, onSelect)
  useVonaDirection(map, detail?.code === selectedCode ? detail : null)
  // Gempa/tsunami dan gerakan tanah ikut tampil di peta beranda (kabar yang punya koordinat).
  const navigate = useNavigate()
  const alerts = useData<AlertSummary[]>('/api/public/alerts?limit=50', true, 30000)
  useHazardEventMarkers(map, alerts.data?.data ?? EMPTY, (id) => navigate(`/kabar/${id}`))
  useZoneLayer(map, geometry, ZONE_COLOR)
  useWmsLayers(map, showWms ? active : NO_LAYERS, month)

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

  // Pandangan nasional menyisakan ruang di bawah untuk bar level, supaya Jawa tidak tertutup.
  // Hanya sekali saat peta siap; perpindahan berikutnya diatur efek kamera di bawah.
  const fitted = useRef(false)
  useEffect(() => {
    if (!map || fitted.current) return
    fitted.current = true
    if (!selectedCode)
      map.fitBounds(INDONESIA, { padding: nationalPadding(compact), duration: 0 })
  }, [map, selectedCode, compact])

  // Kamera: ke zona resmi kalau ada, ke puncak kalau belum, kembali ke Indonesia kalau tidak ada pilihan.
  const hadSelection = useRef(false)
  useEffect(() => {
    if (!map) return
    const duration = prefersReducedMotion() ? 0 : 180
    const padding = compact ? 28 : 72
    if (geometry) {
      map.fitBounds(bounds(geometry), { padding, maxZoom: 12.5, duration })
      hadSelection.current = true
    } else if (selected) {
      map.flyTo({ center: [selected.lng, selected.lat], zoom: 10.5, duration })
      hadSelection.current = true
    } else if (hadSelection.current) {
      map.fitBounds(INDONESIA, { padding: nationalPadding(compact), duration })
      hadSelection.current = false
    }
  }, [map, geometry, selected, compact])

  const toggle = useCallback(
    (id: WmsLayerId) =>
      setActive((cur) =>
        cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id],
      ),
    [],
  )
  const closePanel = useCallback(() => {
    setPanelOpen(false)
    layerButton.current?.focus()
  }, [])

  const zoneDate = detail?.official_zone?.TIM
  const wmsWarning = wmsBasi === null ? null : `Sebagian lapisan PVMBG kedaluwarsa.${
    wmsBasi ? ` Tile tertua diambil ${formatWaktu(wmsBasi)}.` : ''}`

  return (
    <MapView
      onMap={setMap}
      cooperative={false}
      label="Peta gunung api Indonesia dengan penanda level"
      className={className}
    >
      {showWms && (
        <button
          ref={layerButton}
          type="button"
          aria-expanded={panelOpen}
          onClick={() => setPanelOpen((o) => !o)}
          className="lift absolute top-3 right-3 z-10 inline-flex h-11 items-center gap-2 rounded-kontrol bg-kertas px-3 text-sm font-semibold shadow-apung hover:bg-abu"
        >
          <Layers className="size-4" aria-hidden="true" />
          Lapisan
          <span className="tabular grid h-5 min-w-5 place-items-center rounded-full bg-nila px-1 text-[11px] text-kertas">
            {active.length}
          </span>
        </button>
      )}

      {showWms && (wmsFailed || wmsWarning) && !panelOpen && (
        <p role="status" className="absolute right-3 top-16 z-10 max-w-[65%] rounded-kontrol bg-kertas px-3 py-2 text-xs shadow-apung">
          {wmsWarning ?? 'Sebagian lapisan PVMBG tidak tersedia.'}
        </p>
      )}

      {showWms && panelOpen && (
        <LayerPanel
          active={active}
          onToggle={toggle}
          month={month}
          currentMonth={thisMonth}
          onMonthFallback={setMonth}
          zoom={map ? zoom || map.getZoom() : 0}
          failed={wmsFailed}
          stale={wmsWarning}
          onClose={closePanel}
          sheet={compact}
        />
      )}

      {!compact && (
        <div className="pointer-events-none absolute bottom-16 right-3 z-10 flex max-w-[310px] flex-col items-start gap-2">
          {geometry && zoneDate && selected && (
            <p className="pointer-events-auto inline-flex items-center gap-2 rounded-kontrol bg-kertas/95 px-3 py-1.5 text-[12.5px] font-semibold shadow-apung">
              <svg
                width="22"
                height="12"
                viewBox="0 0 22 12"
                aria-hidden="true"
              >
                <rect
                  x="1"
                  y="1"
                  width="20"
                  height="10"
                  rx="2"
                  fill={ZONE_COLOR}
                  fillOpacity="0.16"
                  stroke={ZONE_COLOR}
                  strokeWidth="2"
                  strokeDasharray="4 2.5"
                />
              </svg>
              {showWms ? 'Zona Rekomendasi PVMBG' : 'Zona contoh'} per {formatTanggalZona(zoneDate)}
            </p>
          )}
          <SourceBadge
            variant="overlay"
            attribution={attribution}
            simulated={simulated}
            className="pointer-events-auto"
          />
        </div>
      )}
    </MapView>
  )
}
