import type { Map as MlMap, StyleSpecification } from 'maplibre-gl'

export const SATELLITE_SOURCE = 'sentinel-2'

export const satelliteStyle: StyleSpecification = {
  version: 8,
  sources: {
    [SATELLITE_SOURCE]: {
      type: 'raster',
      tiles: ['https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg'],
      tileSize: 256,
      maxzoom: 14,
      attribution: '<a href="https://cloudless.eox.at/" target="_blank" rel="noopener">EOxCloudless by EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2016)',
    },
  },
  layers: [
    { id: 'background', type: 'background', paint: { 'background-color': '#101b2d' } },
    { id: 'satellite', type: 'raster', source: SATELLITE_SOURCE, paint: { 'raster-fade-duration': 0 } },
  ],
}

/**
 * Tema peta dasar Gethok Tular di atas gaya Positron (OpenFreeMap):
 * daratan abu vulkanik, laut biru batu supaya pulau terbaca tegas,
 * dan bayangan relief supaya kerucut gunung api terlihat.
 */
const PAINT: [layer: string, prop: string, value: unknown][] = [
  ['background', 'background-color', '#f1f0ea'],
  ['water', 'fill-color', '#b7c6cf'],
  ['waterway', 'line-color', '#9fb3bf'],
  ['park', 'fill-color', '#e1e6da'],
  ['landcover_wood', 'fill-color', '#dfe4d8'],
  ['landuse_residential', 'fill-color', '#e8e6de'],
  ['building', 'fill-color', '#e2dfd6'],
  ['boundary_2', 'line-color', '#8f958b'],
  ['boundary_3', 'line-color', '#aeb2a8'],
  ['boundary_disputed', 'line-color', '#aeb2a8'],
  ['water_name_point_label', 'text-color', '#33456f'],
  ['water_name_line_label', 'text-color', '#33456f'],
  ['water_name_point_label', 'text-halo-color', 'rgba(183,198,207,0.6)'],
  ['water_name_line_label', 'text-halo-color', 'rgba(183,198,207,0.6)'],
]

const LABELS = ['label_other', 'label_village', 'label_town', 'label_state', 'label_city', 'label_city_capital']
const COUNTRY_LABELS = ['label_country_1', 'label_country_2', 'label_country_3']

/** Relief dari Terrain Tiles (AWS Open Data, format terrarium). Diambil sampai zoom 12, lalu diperbesar. */
const TERRAIN_SOURCE = 'relief'
const TERRAIN_TILES = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'

function set(map: MlMap, layer: string, prop: string, value: unknown) {
  if (!map.getLayer(layer)) return
  map.setPaintProperty(layer, prop, value)
}

export function applyBasemapTheme(map: MlMap) {
  for (const [layer, prop, value] of PAINT) set(map, layer, prop, value)
  for (const layer of LABELS) {
    set(map, layer, 'text-color', '#1f2328')
    set(map, layer, 'text-halo-color', 'rgba(241,240,234,0.92)')
  }
  for (const layer of COUNTRY_LABELS) {
    set(map, layer, 'text-color', '#5b6058')
    set(map, layer, 'text-halo-color', 'rgba(241,240,234,0.85)')
  }

  if (!map.getSource(TERRAIN_SOURCE)) {
    map.addSource(TERRAIN_SOURCE, {
      type: 'raster-dem',
      tiles: [TERRAIN_TILES],
      encoding: 'terrarium',
      tileSize: 256,
      maxzoom: 12,
      attribution: 'Relief: Terrain Tiles, AWS Open Data',
    })
    // Di bawah laut, supaya relief dasar laut tidak ikut tergambar.
    map.addLayer(
      {
        id: 'relief',
        type: 'hillshade',
        source: TERRAIN_SOURCE,
        paint: {
          'hillshade-shadow-color': '#2f3330',
          'hillshade-highlight-color': '#ffffff',
          'hillshade-accent-color': '#5b6058',
          'hillshade-illumination-direction': 315,
          'hillshade-exaggeration': ['interpolate', ['linear'], ['zoom'], 4, 0.22, 9, 0.42, 13, 0.55],
        },
      },
      map.getLayer('water') ? 'water' : undefined,
    )
  }
}
