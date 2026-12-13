import { DISCLAIMER, SOURCE_NAME } from '../config'
import type { Attribution, Envelope } from '../types'
import { getState } from './store'

export type MockResponse = { status: number; body: unknown }

const MINUTE = 60_000

/** Atribusi tiruan. "Uji data kedaluwarsa" di banner mock membuat semua data basi. */
export function attribution(sourceUpdatedAt: string | null = null): Attribution {
  const stale = getState().staleTest
  return {
    source: SOURCE_NAME,
    example: true,
    fetched_at: new Date(Date.now() - (stale ? 26 : 2) * MINUTE).toISOString(),
    source_updated_at: sourceUpdatedAt,
    stale,
    disclaimer: DISCLAIMER,
  }
}

export function ok<T>(data: T, opts: { sourceUpdatedAt?: string | null; simulated?: boolean; disaster?: boolean } = {}): MockResponse {
  const body: Envelope<T> = {
    data,
    attribution: opts.disaster === false ? null : attribution(opts.sourceUpdatedAt ?? null),
    simulated: opts.simulated ?? false,
  }
  return { status: 200, body }
}

export function plain(body: unknown, status = 200): MockResponse {
  return { status, body }
}

export function fail(status: number, code: string, message: string): MockResponse {
  return { status, body: { error: { code, message } } }
}

export const minutesAgo = (m: number) => new Date(Date.now() - m * MINUTE).toISOString()
export const hoursAgo = (h: number) => minutesAgo(h * 60)
