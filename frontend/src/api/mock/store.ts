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

// Salinan di memori: dipakai bila localStorage tidak tersedia, kosong, atau dari versi lama
// (mode privat browser, Node 25+ tanpa --localstorage-file). Tanpa ini setiap getState() kembali ke awal.
let memory: MockState | null = null

function load(): MockState {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) {
      const parsed = JSON.parse(raw) as MockState
      if (parsed.version === VERSION) return { ...initial(), ...parsed }
    }
  } catch {
    // localStorage tidak tersedia: pakai salinan memori.
  }
  return memory ?? initial()
}

let state: MockState = load()

export function getState(): MockState {
  state = load()
  return state
}

export function update(fn: (draft: MockState) => MockState) {
  state = fn(load())
  memory = state
  try {
    localStorage.setItem(KEY, JSON.stringify(state))
  } catch {
    // localStorage penuh atau diblokir: tetap jalan di memori.
  }
}

export function resetMock() {
  state = initial()
  memory = null
  try {
    localStorage.removeItem(KEY)
  } catch {
    // abaikan
  }
}
