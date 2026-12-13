import type { MockRoute } from '../router'
import { fail, ok } from '../http'
import { getState, update } from '../store'

function pending() {
  return getState()
    .operations.households.filter(
      (h) => h.status !== 'aman' && h.status !== 'mandiri',
    )
    .flatMap((h) =>
      h.vulnerable
        .filter((p) => !p.picked_up_at)
        .map((p, i) => ({ ...p, id: h.id + ':' + i })),
    )
    .sort((a, b) => b.priority - a.priority)
}
export const pickupRoutes: MockRoute[] = [
  {
    method: 'GET', path: '/api/ops/vehicles', auth: ['admin', 'bpbd', 'desa'],
    handler: () => ok([0, 1, 2].map((i) => {
      const s = getState().operations.shelters[i]
      return { id: `vehicle-${i + 1}`, name: `Kendaraan desa ${i + 1}`, seats: 8, wheelchair: i === 1, status: 'tersedia',
        lat: i < 2 ? s.lat : null, lng: i < 2 ? s.lng : null }
    }), { disaster: false, simulated: getState().simulation.enabled }),
  },
  {
    method: 'GET',
    path: '/api/ops/vulnerable',
    auth: ['admin', 'bpbd', 'desa'],
    handler: () =>
      ok(getState().simulation.enabled ? pending() : [], {
        simulated: getState().simulation.enabled,
        disaster: false,
      }),
  },
  {
    method: 'POST',
    path: '/api/ops/pickups/plan',
    auth: ['admin', 'bpbd', 'desa'],
    handler: () => {
      if (!getState().simulation.enabled)
        return fail(409, 'simulation', 'Aktifkan latihan terlebih dahulu.')
      const rows = pending()
      return ok(
        {
          vehicles: [0, 1, 2].map((i) => ({
            name: `Kendaraan desa ${i + 1}`,
            seats: 8,
            stops: rows.slice(i * 8, (i + 1) * 8),
          })),
        },
        { simulated: true, disaster: false },
      )
    },
  },
  {
    method: 'POST',
    path: '/api/ops/pickups/:id/done',
    auth: ['admin', 'bpbd', 'desa'],
    handler: ({ params, body }) => {
      if (
        !getState().simulation.enabled ||
        !(body as { confirm?: boolean })?.confirm
      )
        return fail(
          422,
          'confirmation',
          'Aktifkan latihan dan konfirmasi penjemputan.',
        )
      const [id, index] = params.id.split(':')
      const h = getState().operations.households.find((h) => h.id === id)
      if (!h?.vulnerable[Number(index)])
        return fail(404, 'person', 'Warga tidak ditemukan.')
      update((s) => ({
        ...s,
        operations: {
          ...s.operations,
          households: s.operations.households.map((h) =>
            h.id === id
              ? {
                  ...h,
                  vulnerable: h.vulnerable.map((p, i) =>
                    i === Number(index)
                      ? { ...p, picked_up_at: new Date().toISOString() }
                      : p,
                  ),
                }
              : h,
          ),
        },
      }))
      return ok(true, { simulated: true, disaster: false })
    },
  },
]
