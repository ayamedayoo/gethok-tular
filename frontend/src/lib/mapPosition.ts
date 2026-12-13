export function hasPosition<T extends { lat: number | null; lng: number | null }>(point: T): point is T & { lat: number; lng: number } {
  return typeof point.lat === 'number' && typeof point.lng === 'number' && Number.isFinite(point.lat) && Number.isFinite(point.lng) && Math.abs(point.lat) <= 90 && Math.abs(point.lng) <= 180
}
