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
import { roadRoutes } from './routes/roads'
import { recoveryRoutes } from './routes/recovery'
import { dampakRoutes } from './routes/dampak'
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
  ...roadRoutes,
  ...recoveryRoutes,
  ...dampakRoutes,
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
  const plainBody = body instanceof FormData ? await formToObject(body) : body
  return dispatch(table, method, path, plainBody, userFromToken(token))
}

/** Unggahan foto di mode contoh: diperkecil ke 640 px dan disimpan sebagai data URL di browser. */
async function formToObject(form: FormData): Promise<Record<string, unknown>> {
  const out: Record<string, unknown> = {}
  for (const [key, value] of form.entries())
    out[key] = value instanceof File ? await shrink(value) : value
  return out
}

async function shrink(file: File): Promise<string> {
  if (!file.type.startsWith('image/')) return ''
  const bitmap = await createImageBitmap(file)
  const scale = Math.min(1, 640 / Math.max(bitmap.width, bitmap.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(bitmap.width * scale)
  canvas.height = Math.round(bitmap.height * scale)
  canvas.getContext('2d')?.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  return canvas.toDataURL('image/jpeg', 0.72)
}
