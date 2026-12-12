import maplibregl, { type Map as MlMap } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { BASEMAP_STYLE } from '../../api/config'
import { applyBasemapTheme } from './basemap'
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
  'CooperativeGesturesHandler.WindowsHelpText':
    'Tekan Ctrl sambil menggulir untuk memperbesar peta',
  'CooperativeGesturesHandler.MacHelpText':
    'Tekan ⌘ sambil menggulir untuk memperbesar peta',
  'CooperativeGesturesHandler.MobileHelpText':
    'Gunakan dua jari untuk menggeser peta',
}

const LABEL_ID = [
  'coalesce',
  ['get', 'name:id'],
  ['get', 'name:latin'],
  ['get', 'name'],
]

/** Nama tempat dalam bahasa Indonesia kalau tersedia di data OSM ("Laut Jawa"), lalu huruf Latin. */
function applyIndonesianLabels(map: MlMap) {
  for (const layer of map.getStyle().layers) {
    if (layer.type !== 'symbol') continue
    const field = map.getLayoutProperty(layer.id, 'text-field')
    if (field && JSON.stringify(field).includes('name'))
      map.setLayoutProperty(layer.id, 'text-field', LABEL_ID)
  }
}

type Props = {
  /** Dipanggil sekali setelah gaya peta selesai dimuat, dan dengan null saat peta dibongkar. */
  onMap: (map: MlMap | null) => void
  /** Di HP, peta ada di tengah halaman: geser satu jari tetap menggulir halaman. */
  cooperative?: boolean
  label: string
  className?: string
  children?: ReactNode
}

/**
 * Peta dasar MapLibre dengan gaya vektor OpenFreeMap (open source, data OpenStreetMap).
 * Komponen ini hanya membuat dan membongkar peta; lapisan diatur oleh pemakainya lewat onMap.
 */
export function MapView({
  onMap,
  cooperative = false,
  label,
  className = '',
  children,
}: Props) {
  const [satellite, setSatellite] = useState(false)
  const [ready, setReady] = useState<MlMap | null>(null)
  const ref = useRef<HTMLDivElement>(null)
  const onMapRef = useRef(onMap)

  useEffect(() => {
    onMapRef.current = onMap
  })

  useEffect(() => {
    const container = ref.current
    if (!container) return
    const map = new maplibregl.Map({
      container,
      style: BASEMAP_STYLE,
      bounds: INDONESIA,
      fitBoundsOptions: { padding: 24 },
      maxZoom: 17,
      minZoom: 3,
      attributionControl: { compact: false },
      cooperativeGestures: cooperative,
      locale: LOCALE,
      dragRotate: false,
      pitchWithRotate: false,
    })
    map.touchZoomRotate.disableRotation()
    map.addControl(
      new maplibregl.NavigationControl({ showCompass: false }),
      'top-left',
    )
    map.addControl(
      new maplibregl.ScaleControl({ unit: 'metric' }),
      'bottom-right',
    )
    map.getCanvas().setAttribute('aria-label', label)

    let alive = true
    // Diserahkan begitu gaya siap (sebelum semua tile selesai) supaya penanda langsung tampil.
    map.once('style.load', () => {
      if (!alive) return
      applyIndonesianLabels(map)
      applyBasemapTheme(map)
      const firstRoad = map.getStyle().layers.find((l) => l.type === 'symbol')
      map.addSource('nasa-blue-marble', {
        type: 'raster',
        tileSize: 256,
        maxzoom: 8,
        attribution: 'Citra: NASA Blue Marble / GIBS',
        tiles: [
          'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_ShadedRelief_Bathymetry/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg',
        ],
      })
      map.addLayer(
        {
          id: 'nasa-blue-marble',
          type: 'raster',
          source: 'nasa-blue-marble',
          paint: { 'raster-saturation': -0.24 },
        },
        firstRoad?.id,
      )
      for (const layer of map.getStyle().layers) {
        if (layer.type === 'line') map.moveLayer(layer.id, firstRoad?.id)
      }
      setReady(map)
      onMapRef.current(map)
    })
    return () => {
      alive = false
      onMapRef.current(null)
      map.remove()
    }
  }, [cooperative, label])

  useEffect(() => {
    if (ready?.getLayer('nasa-blue-marble'))
      ready.setLayoutProperty(
        'nasa-blue-marble',
        'visibility',
        satellite ? 'visible' : 'none',
      )
  }, [ready, satellite])

  return (
    <div
      className={`relative isolate overflow-hidden bg-[#f1f0ea] ${className}`}
    >
      <div ref={ref} className="h-full w-full" />
      <div
        aria-label="Peta dasar"
        className="absolute top-3 left-14 z-10 flex rounded-full bg-white p-1 shadow-apung"
      >
        {['Peta', 'Satelit'].map((title, i) => (
          <button
            key={title}
            type="button"
            aria-pressed={satellite === Boolean(i)}
            onClick={() => setSatellite(Boolean(i))}
            className={`min-h-11 rounded-full px-3 text-xs font-bold ${satellite === Boolean(i) ? 'bg-basal text-white' : 'text-batu'}`}
          >
            {title}
          </button>
        ))}
      </div>
      {satellite && (
        <span className="pointer-events-none absolute top-16 left-14 z-10 rounded bg-white/95 px-2 py-1 text-[10px] text-batu">
          Citra historis NASA Blue Marble
        </span>
      )}
      {children}
    </div>
  )
}
