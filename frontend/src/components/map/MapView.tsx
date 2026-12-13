import maplibregl, { type Map as MlMap } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { Maximize2, Minimize2, LoaderCircle } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { BASEMAP_STYLE } from '../../api/config'
import { applyBasemapTheme } from './basemap'
import { INDONESIA } from './bounds'

/** Citra satelit utama: Esri World Imagery (tajam sampai dusun, relief dasar laut di zoom kecil). */
const SATELLITE = 'esri-world-imagery'
/** Cadangan bila Esri tidak terjangkau: Sentinel-2 EOxCloudless 2016. */
const FALLBACK = 'sentinel-2016'
/** Peta Rupabumi Indonesia (BIG): peta dasar resmi, detail sampai dusun, hanya wilayah Indonesia. */
const RBI = 'big-rbi'
const RBI_TILES =
  'https://geoservices.big.go.id/rbi/rest/services/BASEMAP/Rupabumi_Indonesia/MapServer/tile/{z}/{y}/{x}'
/** Cakupan cache RBI; tile di luar kotak ini tidak diminta (server menjawab 404). */
const RBI_BOUNDS: [number, number, number, number] = [89.9, -14.1, 144.1, 8.5]
/** Batas geser peta: sekitar Indonesia, cukup longgar supaya HP tetap bisa melihat seluruh kepulauan. */
const PAN_LIMIT: [[number, number], [number, number]] = [
  [75, -35],
  [160, 28],
]
type Basemap = 'rbi' | 'satelit'
const LOCALE = {
  'AttributionControl.ToggleAttribution': 'Atribusi peta',
  'NavigationControl.ZoomIn': 'Perbesar',
  'NavigationControl.ZoomOut': 'Perkecil',
  'NavigationControl.ResetBearing': 'Arah utara',
  'Map.Title': 'Peta',
  'Popup.Close': 'Tutup',
  'ScaleControl.Kilometers': 'km',
  'ScaleControl.Meters': 'm',
  'CooperativeGesturesHandler.WindowsHelpText':
    'Tekan Ctrl sambil menggulir untuk memperbesar',
  'CooperativeGesturesHandler.MacHelpText':
    'Tekan ⌘ sambil menggulir untuk memperbesar',
  'CooperativeGesturesHandler.MobileHelpText':
    'Gunakan dua jari untuk menggeser',
}
const LABEL_ID = [
  'coalesce',
  ['get', 'name:id'],
  ['get', 'name:latin'],
  ['get', 'name'],
]

type Props = {
  onMap: (map: MlMap | null) => void
  cooperative?: boolean
  label: string
  className?: string
  children?: ReactNode
}

export function MapView({
  onMap,
  cooperative = false,
  label,
  className = '',
  children,
}: Props) {
  const container = useRef<HTMLDivElement>(null)
  const callback = useRef(onMap)
  const [map, setMap] = useState<MlMap | null>(null)
  const [basemap, setBasemap] = useState<Basemap>('satelit')
  const [rbiFailed, setRbiFailed] = useState(false)
  const baseLines = useRef<string[]>([])
  const satellite = basemap === 'satelit'
  const rbi = basemap === 'rbi' && !rbiFailed
  const [expanded, setExpanded] = useState(false)
  const [source, setSource] = useState(SATELLITE)
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)
  const [online, setOnline] = useState(navigator.onLine)
  const camera = useRef<{ center: [number, number]; zoom: number } | null>(null)

  useEffect(() => {
    const update = () => setOnline(navigator.onLine)
    window.addEventListener('online', update)
    window.addEventListener('offline', update)
    return () => {
      window.removeEventListener('online', update)
      window.removeEventListener('offline', update)
    }
  }, [])

  useEffect(() => {
    callback.current = onMap
  })
  useEffect(() => {
    if (!container.current) return
    const instance = new maplibregl.Map({
      container: container.current,
      style: online
        ? BASEMAP_STYLE
        : {
            version: 8,
            sources: {},
            layers: [
              {
                id: 'background',
                type: 'background',
                paint: { 'background-color': '#e1e4df' },
              },
            ],
          },
      bounds: INDONESIA,
      maxBounds: PAN_LIMIT,
      fitBoundsOptions: { padding: 32 },
      maxZoom: 17,
      minZoom: 3,
      attributionControl: { compact: false },
      cooperativeGestures: cooperative,
      locale: LOCALE,
      dragRotate: false,
      pitchWithRotate: false,
    })
    if (camera.current) instance.jumpTo(camera.current)
    instance.touchZoomRotate.disableRotation()
    instance.addControl(
      new maplibregl.NavigationControl({ showCompass: false }),
      'top-left',
    )
    instance.addControl(
      new maplibregl.ScaleControl({ unit: 'metric' }),
      'bottom-right',
    )
    instance.getCanvas().setAttribute('aria-label', label)
    // MapLibre melewatkan laporan ukuran pertama. Kalau kotak peta baru berukuran setelah peta dibuat,
    // kanvas tertahan di 400×300; samakan lagi setiap kali ukurannya berbeda.
    const box = container.current
    const fit = new ResizeObserver(() => {
      const canvas = instance.getCanvas()
      if (
        canvas.clientWidth !== box.clientWidth ||
        canvas.clientHeight !== box.clientHeight
      )
        instance.resize()
    })
    fit.observe(box)
    let alive = true
    const timeout = window.setTimeout(() => {
      if (alive) {
        setLoading(false)
        setFailed(!instance.isStyleLoaded())
      }
    }, 15000)
    instance.once('idle', () => {
      if (!alive) return
      window.clearTimeout(timeout)
      setLoading(false)
      setFailed(false)
    })
    // Satu tile yang hilang wajar; kalau berulang, server dianggap tidak terjangkau dan peta pindah ke cadangan.
    let rbiErrors = 0
    let satelliteErrors = 0
    instance.on('error', (event) => {
      if (!alive) return
      const sourceId = (event as { sourceId?: string }).sourceId
      if (sourceId === SATELLITE && ++satelliteErrors >= 6) setSource(FALLBACK)
      if (sourceId === RBI && ++rbiErrors >= 6) setRbiFailed(true)
    })
    instance.once('style.load', () => {
      if (!alive) return
      if (!online) {
        window.clearTimeout(timeout)
        setLoading(false)
        setMap(instance)
        callback.current(instance)
        return
      }
      for (const layer of instance.getStyle().layers) {
        if (
          layer.type === 'symbol' &&
          instance.getLayoutProperty(layer.id, 'text-field')
        )
          instance.setLayoutProperty(layer.id, 'text-field', LABEL_ID)
      }
      applyBasemapTheme(instance)
      const before = instance
        .getStyle()
        .layers.find((l) => l.type === 'symbol')?.id
      instance.addSource(SATELLITE, {
        type: 'raster',
        tileSize: 256,
        maxzoom: 18,
        tiles: [
          'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        ],
        attribution:
          'Powered by <a href="https://www.esri.com">Esri</a> · Citra: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
      })
      instance.addSource(FALLBACK, {
        type: 'raster',
        tileSize: 256,
        maxzoom: 14,
        tiles: [
          'https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg',
        ],
        attribution:
          '<a href="https://cloudless.eox.at">EOxCloudless</a> by <a href="https://eox.at">EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2016) · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>',
      })
      instance.addSource(RBI, {
        type: 'raster',
        tileSize: 256,
        maxzoom: 17,
        bounds: RBI_BOUNDS,
        tiles: [RBI_TILES],
        attribution:
          'Peta Rupabumi Indonesia © <a href="https://tanahair.indonesia.go.id">Badan Informasi Geospasial</a>',
      })
      for (const id of [FALLBACK, SATELLITE, RBI])
        instance.addLayer(
          {
            id,
            type: 'raster',
            source: id,
            layout: { visibility: 'none' },
            paint:
              id === RBI
                ? { 'raster-fade-duration': 0, 'raster-saturation': -0.2 }
                : { 'raster-fade-duration': 0 },
          },
          before,
        )
      baseLines.current = []
      for (const layer of instance.getStyle().layers) {
        if (layer.type === 'line') instance.moveLayer(layer.id, before)
        if (layer.type === 'line' || layer.type === 'symbol')
          baseLines.current.push(layer.id)
      }
      setMap(instance)
      callback.current(instance)
    })
    return () => {
      alive = false
      const center = instance.getCenter()
      camera.current = {
        center: [center.lng, center.lat],
        zoom: instance.getZoom(),
      }
      window.clearTimeout(timeout)
      fit.disconnect()
      callback.current(null)
      instance.remove()
    }
  }, [cooperative, label, online])

  useEffect(() => {
    if (!map?.getStyle()) return
    for (const id of [SATELLITE, FALLBACK])
      if (map.getLayer(id))
        map.setLayoutProperty(
          id,
          'visibility',
          satellite && source === id ? 'visible' : 'none',
        )
    if (map.getLayer(RBI))
      map.setLayoutProperty(RBI, 'visibility', rbi ? 'visible' : 'none')
    // RBI sudah memuat jalan, sungai, dan nama tempat; garis dan label peta vektor hanya untuk satelit dan cadangan.
    for (const id of baseLines.current) {
      const layer = map.getLayer(id)
      if (!layer) continue
      map.setLayoutProperty(id, 'visibility', rbi ? 'none' : 'visible')
      // Di atas citra, jalan dibuat tembus pandang supaya tekstur medan tetap terbaca.
      if (layer.type === 'line')
        map.setPaintProperty(id, 'line-opacity', satellite ? 0.55 : 1)
    }
    for (const layer of map.getStyle().layers) {
      if (
        layer.type !== 'symbol' ||
        !map.getLayoutProperty(layer.id, 'text-field')
      )
        continue
      map.setPaintProperty(
        layer.id,
        'text-color',
        satellite ? '#f7f8f5' : '#33404c',
      )
      map.setPaintProperty(
        layer.id,
        'text-halo-color',
        satellite ? 'rgba(10,24,35,0.9)' : '#f5f4ef',
      )
      map.setPaintProperty(layer.id, 'text-halo-width', 1.2)
    }
  }, [map, satellite, source, rbi])

  useEffect(() => {
    if (!expanded) {
      map?.resize()
      return
    }
    const old = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !document.querySelector('[role="dialog"]'))
        setExpanded(false)
    }
    window.addEventListener('keydown', escape)
    map?.resize()
    return () => {
      document.body.style.overflow = old
      window.removeEventListener('keydown', escape)
      map?.resize()
    }
  }, [expanded, map])

  return (
    <div
      className={`map-surface ${expanded ? 'map-expanded' : className}`}
      data-expanded={expanded}
    >
      <div ref={container} className="h-full w-full" />
      <div className="map-basemap" role="group" aria-label="Peta dasar">
        {['Peta', 'Satelit'].map((title, i) => (
          <button
            key={title}
            type="button"
            aria-pressed={satellite === Boolean(i)}
            onClick={() => setBasemap(i ? 'satelit' : 'rbi')}
          >
            {title}
          </button>
        ))}
      </div>
      <button
        className="map-expand"
        type="button"
        aria-label={expanded ? 'Pulihkan ukuran peta' : 'Maksimalkan peta'}
        aria-pressed={expanded}
        onClick={() => setExpanded((v) => !v)}
      >
        {expanded ? (
          <Minimize2 className="size-5" />
        ) : (
          <Maximize2 className="size-5" />
        )}
      </button>
      {satellite && online && (
        <span className="map-vintage">
          {source === SATELLITE
            ? 'Esri World Imagery · citra arsip'
            : 'Sentinel-2 · citra 2016'}
        </span>
      )}
      {rbi && online && <span className="map-vintage">Rupabumi Indonesia · BIG</span>}
      {loading && (
        <div role="status" className="map-notice">
          <LoaderCircle className="size-4 animate-spin" />
          Memuat peta…
        </div>
      )}
      {failed && (
        <div role="status" className="map-notice">
          Peta dasar belum dapat dimuat. Periksa koneksi internet.
        </div>
      )}
      {!online && (
        <div role="status" className="map-notice">
          Peta dasar perlu internet. Titik dan rute yang tersedia tetap
          ditampilkan.
        </div>
      )}
      {children}
    </div>
  )
}
