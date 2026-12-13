import { Map as RoadIcon, Maximize, Minimize, Satellite } from 'lucide-react'
import maplibregl, { type CameraOptions, type LngLatBoundsLike, type Map as MlMap } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { BASEMAP_STYLE } from '../../api/config'
import { applyBasemapTheme, SATELLITE_SOURCE, satelliteStyle } from './basemap'
import { INDONESIA } from './bounds'

const LOCALE = {
  'AttributionControl.ToggleAttribution': 'Tampilkan atau sembunyikan atribusi',
  'NavigationControl.ZoomIn': 'Perbesar',
  'NavigationControl.ZoomOut': 'Perkecil',
  'NavigationControl.ResetBearing': 'Kembalikan arah utara',
  'GeolocateControl.FindMyLocation': 'Cari lokasi saya',
  'GeolocateControl.LocationNotAvailable': 'Lokasi tidak tersedia',
  'Map.Title': 'Peta',
  'Popup.Close': 'Tutup',
  'ScaleControl.Kilometers': 'km',
  'ScaleControl.Meters': 'm',
  'CooperativeGesturesHandler.WindowsHelpText': 'Tekan Ctrl sambil menggulir untuk memperbesar peta',
  'CooperativeGesturesHandler.MacHelpText': 'Tekan ⌘ sambil menggulir untuk memperbesar peta',
  'CooperativeGesturesHandler.MobileHelpText': 'Gunakan dua jari untuk menggeser peta',
}

const LABEL_ID = ['coalesce', ['get', 'name:id'], ['get', 'name:latin'], ['get', 'name']]

/** Nama tempat dalam bahasa Indonesia kalau tersedia di data OSM ("Laut Jawa"), lalu huruf Latin. */
function applyIndonesianLabels(map: MlMap) {
  for (const layer of map.getStyle().layers) {
    if (layer.type !== 'symbol') continue
    const field = map.getLayoutProperty(layer.id, 'text-field')
    if (field && JSON.stringify(field).includes('name')) map.setLayoutProperty(layer.id, 'text-field', LABEL_ID)
  }
}

type Props = {
  /** Dipanggil sekali setelah gaya peta selesai dimuat, dan dengan null saat peta dibongkar. */
  onMap: (map: MlMap | null) => void
  /** Di HP, peta ada di tengah halaman: geser satu jari tetap menggulir halaman. */
  cooperative?: boolean
  initialBounds?: LngLatBoundsLike
  bottomPadding?: number
  label: string
  className?: string
  children?: ReactNode
}

/**
 * Peta dasar MapLibre dengan gaya vektor OpenFreeMap (open source, data OpenStreetMap).
 * Komponen ini hanya membuat dan membongkar peta; lapisan diatur oleh pemakainya lewat onMap.
 */
export function MapView({ onMap, cooperative = false, initialBounds = INDONESIA, bottomPadding = 24, label, className = '', children }: Props) {
  const ref = useRef<HTMLDivElement>(null)
  const frame = useRef<HTMLDivElement>(null)
  const expandButton = useRef<HTMLButtonElement>(null)
  const mapRef = useRef<MlMap | null>(null)
  const camera = useRef<CameraOptions | null>(null)
  const onMapRef = useRef(onMap)
  const [satellite, setSatellite] = useState(true)
  const [expanded, setExpanded] = useState(false)
  const [failure, setFailure] = useState<'tile' | 'map' | null>(null)

  useEffect(() => {
    onMapRef.current = onMap
  })

  useEffect(() => {
    const container = ref.current
    if (!container) return
    let map: MlMap
    try {
      map = new maplibregl.Map({
        container,
        style: satellite ? satelliteStyle : BASEMAP_STYLE,
        ...(camera.current ?? {
          bounds: initialBounds,
          fitBoundsOptions: { padding: { top: 24, bottom: bottomPadding, left: 20, right: 20 } },
        }),
        maxZoom: 17,
        minZoom: 1.5,
        attributionControl: { compact: true },
        cooperativeGestures: cooperative,
        locale: LOCALE,
        dragRotate: false,
        pitchWithRotate: false,
        renderWorldCopies: false,
      })
    } catch {
      container.replaceChildren()
      queueMicrotask(() => setFailure('map'))
      return
    }
    mapRef.current = map
    map.touchZoomRotate.disableRotation()
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left')
    map.getCanvas().setAttribute('aria-label', label)

    map.on('error', (e: { sourceId?: string }) => {
      if (satellite && e.sourceId === SATELLITE_SOURCE) setFailure('tile')
      if (!satellite && !map.getStyle()) setFailure('map')
    })
    map.once('style.load', () => {
      if (!satellite) {
        applyIndonesianLabels(map)
        applyBasemapTheme(map)
      }
      onMapRef.current(map)
    })
    return () => {
      mapRef.current = null
      onMapRef.current(null)
      map.remove()
    }
  }, [cooperative, label, initialBounds, bottomPadding, satellite])

  useEffect(() => {
    const map = mapRef.current
    if (!map) return
    map.resize()
    if (expanded || !cooperative) map.cooperativeGestures.disable()
    else map.cooperativeGestures.enable()
  }, [cooperative, expanded, satellite, initialBounds, bottomPadding, label])

  useEffect(() => {
    if (!expanded || !frame.current) return
    const hidden: HTMLElement[] = []
    for (let node: HTMLElement | null = frame.current; node?.parentElement && node !== document.body; node = node.parentElement) {
      for (const sibling of node.parentElement.children) {
        if (!(sibling instanceof HTMLElement) || sibling === node || sibling.inert) continue
        sibling.inert = true
        hidden.push(sibling)
      }
    }
    const overflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape' || event.defaultPrevented) return
      setExpanded(false)
      expandButton.current?.focus()
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => {
      document.body.style.overflow = overflow
      for (const sibling of hidden) sibling.inert = false
      window.removeEventListener('keydown', closeOnEscape)
    }
  }, [expanded])

  function changeBasemap() {
    const map = mapRef.current
    if (map) camera.current = { center: map.getCenter(), zoom: map.getZoom() }
    setFailure(null)
    setSatellite(!satellite)
  }

  return (
    <div className={`relative ${className}`}>
      <div
        ref={frame}
        role={expanded ? 'dialog' : undefined}
        aria-modal={expanded || undefined}
        aria-label={expanded ? label : undefined}
        className={`gt-map-frame isolate overflow-hidden bg-[#101b2d] ${expanded ? 'gt-map-expanded fixed inset-0 z-50' : 'absolute inset-0 rounded-[inherit]'}`}
      >
        <div ref={ref} className="relative z-0 h-full w-full" />
        <div className="gt-map-controls">
          <button type="button" onClick={changeBasemap} title={satellite ? 'Ganti ke peta jalan' : 'Ganti ke satelit'} className="gt-map-button">
            {satellite ? <Satellite className="size-4" aria-hidden="true" /> : <RoadIcon className="size-4" aria-hidden="true" />}
            <span>{satellite ? 'Satelit' : 'Peta jalan'}</span>
          </button>
          <button
            ref={expandButton}
            type="button"
            onClick={() => setExpanded(!expanded)}
            aria-label={expanded ? 'Kecilkan peta' : 'Maksimalkan peta'}
            title={expanded ? 'Kecilkan peta' : 'Maksimalkan peta'}
            className="gt-map-button aspect-square"
          >
            {expanded ? <Minimize className="size-[18px]" aria-hidden="true" /> : <Maximize className="size-[18px]" aria-hidden="true" />}
          </button>
        </div>
        {children}
        {failure && (
          <p role="status" className="pointer-events-none absolute top-[68px] left-3 z-20 w-max max-w-[min(65%,19rem)] rounded-kontrol border border-basi/45 bg-basi-muda px-2.5 py-1.5 text-xs font-semibold text-basi shadow-apung">
            {failure === 'tile' ? 'Citra satelit belum lengkap.' : 'Peta belum bisa dimuat.'}
          </p>
        )}
      </div>
    </div>
  )
}
