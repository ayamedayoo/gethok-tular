import { initialOperations, type OperationsState } from './data/evacuation'
/**
 * Keadaan data contoh, disimpan di localStorage supaya alur demo tidak hilang saat halaman dimuat ulang.
 * Hanya dipakai saat VITE_API_MODE=mock; tidak ikut ke build live.
 */
export type MockState = {
  operations: OperationsState
  version: number
  staleTest: boolean
  simulation: {
    enabled: boolean
    scenario: string | null
    started_at: string | null
  }
}

const KEY = 'gethok-tular:mock'
const VERSION = 2

function initial(): MockState {
  return {
    operations: initialOperations(),
    version: VERSION,
    staleTest: false,
    simulation: { enabled: false, scenario: null, started_at: null },
  }
}

function load(): MockState {
  try {
    const raw = localStorage.getItem(KEY)
    if (!raw) return initial()
    const parsed = JSON.parse(raw) as MockState
    return parsed.version === VERSION ? { ...initial(), ...parsed } : initial()
  } catch {
    return initial()
  }
}

let state: MockState = load()

export function getState(): MockState {
  state = load()
  return state
}

export function update(fn: (draft: MockState) => MockState) {
  state = fn(load())
  try {
    localStorage.setItem(KEY, JSON.stringify(state))
  } catch {
    // localStorage penuh atau diblokir: tetap jalan di memori.
  }
}

export function resetMock() {
  state = initial()
  try {
    localStorage.removeItem(KEY)
  } catch {
    // abaikan
  }
}
