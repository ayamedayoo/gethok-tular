import { useVolcanoes } from '../../api/queries'
import { PageHeader } from '../../components/PageHeader'
import { byLevelThenName } from '../../lib/levels'

export default function GunungPage() {
  const { data, isPending, isError } = useVolcanoes()
  const list = data ? [...data.data].sort(byLevelThenName) : []

  return (
    <div className="mx-auto max-w-7xl px-4 py-6">
      <PageHeader title="Gunung api hari ini" description="Status resmi gunung api di Indonesia dari MAGMA Indonesia, PVMBG." />
      {isPending && <p className="mt-6 text-batu">Memuat status gunung api…</p>}
      {isError && <p className="mt-6 text-level-4">Status gunung api belum bisa dimuat.</p>}
      <ul className="mt-6 divide-y divide-garis">
        {list.map((v) => (
          <li key={v.code} className="py-2">
            {v.name}: {v.level_text}
          </li>
        ))}
      </ul>
    </div>
  )
}
