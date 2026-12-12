import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from './client'
import { setSimulationFromHealth } from './simulation'
import type { Envelope } from './types'

export function useData<T>(path: string, enabled = true, interval = 5000) {
  return useQuery({
    queryKey: ['data', path],
    queryFn: () => api.get<Envelope<T>>(path),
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
