import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { setSimulationFromHealth } from './simulation'
import { useSimulationActive } from './simulation'
import { contextualPath } from './context'
import { API_MODE } from './config'
import type { Envelope } from './types'

export function useData<T>(path: string, enabled = true, interval = 5000) {
  const simulation = useSimulationActive()
  return useQuery({
    queryKey: ['data', path, simulation],
    queryFn: () => api.get<Envelope<T>>(contextualPath(path, simulation && API_MODE === 'live')),
    enabled,
    refetchInterval: interval,
    retry: 1,
  })
}
export function usePost<T = unknown>(path: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: unknown) => api.post<Envelope<T>>(path, body),
    onSuccess: async (result) => {
      if (path === '/api/ops/simulation')
        setSimulationFromHealth(
          Boolean((result.data as { enabled?: boolean }).enabled),
        )
      await qc.invalidateQueries()
    },
  })
}
