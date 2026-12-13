import { API_MODE } from './config'
import { useQueries, useQuery } from '@tanstack/react-query'
import { api } from './client'
import { setSimulationFromHealth, useSimulationActive } from './simulation'
import { contextualPath } from './context'
import type { Envelope, Health, VolcanoDetail, VolcanoSummary } from './types'

/**
 * Semua permintaan ke backend Gethok Tular, bukan ke MAGMA. Backend yang mengatur
 * cache dan kuota MAGMA; interval di sini hanya ke server kita sendiri.
 */
export const qk = {
  health: ['health'] as const,
  volcanoes: ['volcanoes'] as const,
  volcano: (code: string) => ['volcano', code] as const,
}

export function useHealth() {
  return useQuery({
    queryKey: qk.health,
    queryFn: async () => {
      const h = await api.get<Health>('/api/public/health')
      if (API_MODE === 'live') {
        const state = await api.get<Envelope<{ enabled: boolean }>>(
          '/api/public/sim/state',
        )
        h.simulation = state.data.enabled
      }
      setSimulationFromHealth(h.simulation)
      return h
    },
    refetchInterval: 15_000,
  })
}

export function useVolcanoes() {
  const simulation = useSimulationActive()
  return useQuery({
    queryKey: [...qk.volcanoes, simulation],
    queryFn: () => api.get<Envelope<VolcanoSummary[]>>(contextualPath('/api/public/volcanoes', simulation && API_MODE === 'live')),
    refetchInterval: 60_000,
  })
}

export function useVolcano(code: string | undefined) {
  const simulation = useSimulationActive()
  return useQuery({
    queryKey: [...qk.volcano(code ?? ''), simulation],
    queryFn: () =>
      api.get<Envelope<VolcanoDetail>>(
        contextualPath(`/api/public/volcanoes/${encodeURIComponent(code!)}`, simulation && API_MODE === 'live'),
      ),
    enabled: Boolean(code),
    refetchInterval: 60_000,
  })
}

/** Detail beberapa gunung sekaligus (mis. yang berstatus Siaga/Awas), berbagi cache dengan useVolcano. */
export function useVolcanoDetails(codes: string[]) {
  const simulation = useSimulationActive()
  return useQueries({
    queries: codes.map((code) => ({
      queryKey: [...qk.volcano(code), simulation],
      queryFn: () =>
        api.get<Envelope<VolcanoDetail>>(
          contextualPath(`/api/public/volcanoes/${encodeURIComponent(code)}`, simulation && API_MODE === 'live'),
        ),
      refetchInterval: 60_000,
    })),
  })
}
