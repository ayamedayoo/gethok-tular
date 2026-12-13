/** Endpoint latihan dipilih eksplisit; data operasi biasa tidak digabung ke daftar latihan. */
export function contextualPath(path: string, simulation: boolean): string {
  if (!simulation) return path
  if (/^\/api\/public\/(alerts|volcanoes)(\/[^/?]+)?(\?|$)/.test(path))
    return path.replace('/api/public/', '/api/public/sim/')
  if (path.startsWith('/api/public/subscribe/'))
    return path + (path.includes('?') ? '&' : '?') + 'simulated=true'
  return path
}
