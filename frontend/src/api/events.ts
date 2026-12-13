import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { API_BASE_URL, API_MODE } from './config'
import { useSimulationActive } from './simulation'
import { beriTahu, type KabarRingkas } from '../lib/akses'

/** SSE dari backend Gethok Tular. Putus koneksi dipulihkan oleh EventSource. */
export function useBackendEvents() {
  const client = useQueryClient()
  const simulated = useSimulationActive()
  useEffect(() => {
    if (API_MODE !== 'live') return
    const stream = new EventSource(
      `${API_BASE_URL}/api/public/stream?simulated=${simulated}`,
      { withCredentials: true },
    )
    const refresh = () => {
      void client.invalidateQueries({
        predicate: (q) =>
          ['data', 'volcanoes', 'volcano'].includes(String(q.queryKey[0])),
      })
    }
    for (const event of ['alert', 'route_update', 'shelter_update'])
      stream.addEventListener(event, refresh)
    // aksesibilitas: getar/kedip/bacakan saat kabar baru (pengaturan di /akses)
    stream.addEventListener('alert', (e) => {
      try {
        beriTahu(JSON.parse((e as MessageEvent<string>).data) as KabarRingkas)
      } catch {
        /* abaikan data rusak */
      }
    })
    return () => stream.close()
  }, [client, simulated])
}
