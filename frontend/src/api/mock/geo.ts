import type { Polygon } from 'geojson'

/**
 * Lingkaran sebagai poligon, KHUSUS data contoh. Di mode live, poligon zona datang dari
 * GetFeatureInfo `ga_rek` lewat backend; frontend tidak pernah menghitung zona resmi.
 */
export function circle(lat: number, lng: number, radiusKm: number, steps = 72): Polygon {
  const ring: [number, number][] = []
  const dLat = radiusKm / 110.574
  const dLng = radiusKm / (111.32 * Math.cos((lat * Math.PI) / 180))
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * 2 * Math.PI
    ring.push([+(lng + dLng * Math.cos(t)).toFixed(6), +(lat + dLat * Math.sin(t)).toFixed(6)])
  }
  return { type: 'Polygon', coordinates: [ring] }
}
