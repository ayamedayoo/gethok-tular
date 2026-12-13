import { pickupRoutes } from './routes/pickups'
import { communityRoutes } from './routes/community'
import { advanceScenario, operationsRoutes } from './routes/operations'
import type { MockResponse } from './http'
import { compile, dispatch } from './router'
import { authRoutes } from './routes/auth'
import { publicRoutes } from './routes/public'
import { sainsRoutes } from './routes/sains'
import { kanalRoutes } from './routes/kanal'
import { wargaRoutes } from './routes/warga'
import { userFromToken } from './users'

export { resetMock } from './store'

const table = compile([
  ...publicRoutes,
  ...wargaRoutes,
  ...authRoutes,
  ...operationsRoutes,
  ...communityRoutes,
  ...pickupRoutes,
  ...sainsRoutes,
  ...kanalRoutes,
])

/** Jeda tiruan supaya keadaan memuat (skeleton) ikut teruji. */
function latency() {
  return new Promise((r) => setTimeout(r, 160 + Math.random() * 260))
}

export async function handleMock(
  method: string,
  path: string,
  body: unknown,
  token: string | null,
): Promise<MockResponse> {
  await latency()
  advanceScenario()
  return dispatch(table, method, path, body, userFromToken(token))
}
