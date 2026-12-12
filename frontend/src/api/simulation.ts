import { useSyncExternalStore } from 'react'

/**
 * Status mode simulasi untuk seluruh aplikasi (PRD F12).
 * Aktif kalau /api/public/health melaporkan simulasi menyala, atau kalau ada
 * respons API yang membawa "simulated": true. Saat aktif, watermark wajib tampil.
 */
let healthSays = false
let seenInResponse = false
const listeners = new Set<() => void>()

function emit() {
  listeners.forEach((l) => l())
}

export function setSimulationFromHealth(active: boolean) {
  const changed = healthSays !== active || (!active && seenInResponse)
  healthSays = active
  if (!active) seenInResponse = false
  if (changed) emit()
}

export function noteSimulatedResponse(simulated: boolean) {
  if (simulated && !seenInResponse) {
    seenInResponse = true
    emit()
  }
}

export function isSimulationActive() {
  return healthSays || seenInResponse
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useSimulationActive() {
  return useSyncExternalStore(subscribe, isSimulationActive)
}
