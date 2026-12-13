import { useQueries, useQuery } from '@tanstack/react-query'
import { api } from './client'
import { setSimulationFromHealth } from './simulation'
import type { Envelope, Health } from './types'
import { volcanoDetail, volcanoSummary, type VolcanoDetailResponse, type VolcanoResponse } from './volcanoes'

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
      setSimulationFromHealth(h.simulation)
      return h
    },
    refetchInterval: 15_000,
  })
}

export function useVolcanoes() {
  return useQuery({
    queryKey: qk.volcanoes,
    queryFn: async () => {
      const response = await api.get<Envelope<VolcanoResponse[]>>('/api/public/volcanoes')
      return { ...response, data: response.data.map(volcanoSummary) }
    },
    refetchInterval: 60_000,
  })
}

export function useVolcano(code: string | undefined) {
  return useQuery({
    queryKey: qk.volcano(code ?? ''),
    queryFn: () => fetchVolcano(code!),
    enabled: Boolean(code),
    refetchInterval: 60_000,
  })
}

/** Detail beberapa gunung sekaligus (mis. yang berstatus Siaga/Awas), berbagi cache dengan useVolcano. */
export function useVolcanoDetails(codes: string[]) {
  return useQueries({
    queries: codes.map((code) => ({
      queryKey: qk.volcano(code),
      queryFn: () => fetchVolcano(code),
      refetchInterval: 60_000,
    })),
  })
}

async function fetchVolcano(code: string) {
  const response = await api.get<Envelope<VolcanoDetailResponse>>(`/api/public/volcanoes/${encodeURIComponent(code)}`)
  return { ...response, data: volcanoDetail(response.data) }
}
