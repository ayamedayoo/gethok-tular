import { API_MODE } from './config'
import { useQueries, useQuery } from '@tanstack/react-query'
import { api } from './client'
import { setSimulationFromHealth } from './simulation'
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
  return useQuery({
    queryKey: qk.volcanoes,
    queryFn: () => api.get<Envelope<VolcanoSummary[]>>('/api/public/volcanoes'),
    refetchInterval: 60_000,
  })
}

export function useVolcano(code: string | undefined) {
  return useQuery({
    queryKey: qk.volcano(code ?? ''),
    queryFn: () =>
      api.get<Envelope<VolcanoDetail>>(
        `/api/public/volcanoes/${encodeURIComponent(code!)}`,
      ),
    enabled: Boolean(code),
    refetchInterval: 60_000,
  })
}

/** Detail beberapa gunung sekaligus (mis. yang berstatus Siaga/Awas), berbagi cache dengan useVolcano. */
export function useVolcanoDetails(codes: string[]) {
  return useQueries({
    queries: codes.map((code) => ({
      queryKey: qk.volcano(code),
      queryFn: () =>
        api.get<Envelope<VolcanoDetail>>(
          `/api/public/volcanoes/${encodeURIComponent(code)}`,
        ),
      refetchInterval: 60_000,
    })),
  })
}
