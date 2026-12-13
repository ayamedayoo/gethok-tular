import { Clock3, Globe2, RotateCw, Search, TriangleAlert } from 'lucide-react'
import { useCallback, useRef } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { ApiError } from '../../api/client'
import { useVolcano, useVolcanoes } from '../../api/queries'
import type { VolcanoLevel, VolcanoSummary } from '../../api/types'
import { SourceBadge } from '../../components/SourceBadge'
import { isLevel } from '../../lib/levels'
import { formatWaktu } from '../../lib/time'
import { useMediaQuery } from '../../lib/useMediaQuery'
import { matchVolcano } from './gunung/grouping'
import { Highlights } from './gunung/Highlights'
import { StatusBoard } from './gunung/StatusBoard'
import { VolcanoDetailPanel } from './gunung/VolcanoDetailPanel'
import { VolcanoList } from './gunung/VolcanoList'
import { VolcanoMap } from './gunung/VolcanoMap'

const NO_VOLCANOES: VolcanoSummary[] = []

export default function GunungPage() {
  const { code: routeCode } = useParams()
  const code = routeCode?.toUpperCase()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const desktop = useMediaQuery('(min-width: 1024px)')
  const search = useRef<HTMLInputElement>(null)
  const listSection = useRef<HTMLDivElement>(null)

  const list = useVolcanoes()
  const detail = useVolcano(code)
  const query = params.get('cari') ?? ''
  const levelParam = Number(params.get('level'))
  const level = isLevel(levelParam) ? levelParam : null

  const setParam = useCallback(
    (key: string, value: string | null) =>
      setParams((p) => {
        const next = new URLSearchParams(p)
        if (value) next.set(key, value)
        else next.delete(key)
        return next
      }, { replace: true, preventScrollReset: true }),
    [setParams],
  )
  const setLevel = (value: VolcanoLevel | null) => setParam('level', value === null ? null : String(value))
  const select = useCallback((value: string) => navigate(`/gunung/${value}`), [navigate])

  function replaceListFilters(value: VolcanoLevel | null) {
    setParams((p) => {
      const next = new URLSearchParams(p)
      if (value === null) next.delete('level')
      else next.set('level', String(value))
      next.delete('cari')
      return next
    }, { replace: true, preventScrollReset: true })
  }

  function openList(value: VolcanoLevel | null) {
    replaceListFilters(value)
    listSection.current?.scrollIntoView({ block: 'start' })
    listSection.current?.focus({ preventScroll: true })
  }

  const volcanoes = list.data?.data ?? NO_VOLCANOES
  const attribution = list.data?.attribution ?? null
  const detailData = detail.data?.data ?? null

  if (code) {
    const map = (
      <VolcanoMap
        volcanoes={volcanoes}
        selectedCode={code}
        selection={detailData ?? undefined}
        detail={detailData}
        onSelect={select}
        attribution={attribution}
        compact={!desktop}
        className={desktop ? 'h-full' : 'mt-6 h-[360px] rounded-panel'}
      />
    )
    let panel
    if (detailData) {
      panel = (
        <VolcanoDetailPanel
          volcano={detailData}
          attribution={detail.data?.attribution ?? null}
          simulated={Boolean(detail.data?.simulated)}
          mapSlot={desktop ? null : map}
          bandClassName="-mx-4 -mt-5 px-4 pt-4 pb-6 lg:-mx-6 lg:-mt-6 lg:px-6 lg:pt-5"
        />
      )
    } else if (detail.isError) {
      const notFound = detail.error instanceof ApiError && detail.error.status === 404
      panel = (
        <Problem
          title={notFound ? 'Gunung tidak ditemukan' : 'Detail gunung belum bisa dimuat'}
          body={notFound ? `Kode “${code}” tidak ada di daftar MAGMA Indonesia.` : 'Periksa koneksi internet, lalu coba lagi.'}
          onRetry={notFound ? undefined : () => detail.refetch()}
        />
      )
    } else {
      panel = <p role="status" className="py-6 text-sm text-batu">Memuat laporan gunung…</p>
    }

    return (
      <div className="lg:grid lg:grid-cols-[minmax(360px,460px)_minmax(0,1fr)]">
        <div className="px-4 pt-5 pb-8 lg:border-r lg:border-garis lg:px-6 lg:pt-6">{panel}</div>
        {desktop && <div className="gt-detail-map sticky top-[65px] h-[calc(100dvh-65px)]">{map}</div>}
      </div>
    )
  }

  const matchingVolcanoes = volcanoes.filter((volcano) => (level === null || volcano.level === level) && matchVolcano(volcano, query))
  const mapTime = attribution?.source_updated_at
  return (
    <div className="mx-auto max-w-[1480px] px-4 pt-6 pb-10 sm:px-6 lg:px-8 lg:pt-9">
      <header className="mb-5 grid grid-cols-[minmax(0,1fr)_auto] items-end gap-x-2.5 sm:mb-6 sm:gap-x-6">
        <div>
          <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold tracking-wide text-nila-tua sm:text-sm">
            <Globe2 className="size-4 shrink-0" aria-hidden="true" /> Indonesia
          </p>
          <h1 className="text-[clamp(2rem,5vw,4rem)] leading-[0.98] font-bold tracking-[-0.061em]">Status gunung api</h1>
          {mapTime && (
            <p className="mt-2.5 flex items-center gap-1.5 text-xs font-medium text-batu sm:text-sm">
              <Clock3 className="size-4 shrink-0" aria-hidden="true" /> Diperbarui {formatWaktu(mapTime)}
            </p>
          )}
        </div>
        {list.data && (
          <button
            type="button"
            onClick={() => search.current?.focus()}
            aria-label="Cari gunung"
            title="Cari gunung"
            className="inline-flex size-11 items-center justify-center gap-2 rounded-kontrol border border-garis-kuat bg-kertas text-sm font-semibold hover:border-nila hover:bg-nila-muda sm:w-auto sm:min-w-40 sm:justify-start sm:px-3.5"
          >
            <Search className="size-[18px] text-nila" aria-hidden="true" /> <span className="hidden sm:inline">Cari gunung</span>
          </button>
        )}
      </header>

      {attribution?.stale && (
        <p role="status" className="mb-4 flex items-start gap-2 rounded-kontrol border border-basi/25 bg-basi-muda px-3 py-2.5 text-sm font-semibold text-basi">
          <TriangleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          Data mungkin kedaluwarsa{mapTime ? `. Status dari ${formatWaktu(mapTime)}.` : '.'}
        </p>
      )}

      <div className="grid items-stretch gap-3 lg:grid-cols-[minmax(0,1fr)_minmax(315px,0.42fr)] lg:gap-x-4">
        <VolcanoMap
          volcanoes={matchingVolcanoes}
          selectedCode={null}
          detail={null}
          onSelect={select}
          attribution={attribution}
          compact={!desktop}
          className="h-[340px] rounded-panel border border-garis sm:h-[400px] lg:col-start-1 lg:row-start-1 lg:h-[435px]"
        />
        {list.data && (
          <>
            <div className="lg:col-start-1 lg:row-start-2">
              <StatusBoard volcanoes={volcanoes} level={level} onLevel={setLevel} />
            </div>
            <div className="min-w-0 lg:col-start-2 lg:row-span-2 lg:row-start-1">
              <Highlights volcanoes={volcanoes} total={volcanoes.length} onWatch={() => openList(2)} onAll={() => openList(null)} />
            </div>
          </>
        )}
      </div>

      <div className="mt-8">
        {list.data ? (
          <>
            <div ref={listSection} tabIndex={-1} className="scroll-mt-20 border-t border-garis pt-5 focus:outline-none">
              <VolcanoList
                volcanoes={volcanoes}
                query={query}
                onQuery={(value) => setParam('cari', value || null)}
                level={level}
                onLevel={setLevel}
                onReset={() => replaceListFilters(null)}
                searchRef={search}
              />
            </div>
            <SourceBadge className="mt-8" attribution={attribution} simulated={list.data.simulated} issuedLabel="Status diperbarui" />
          </>
        ) : list.isError ? (
          <Problem
            title="Status gunung api belum bisa dimuat"
            body="Periksa koneksi internet, lalu coba lagi."
            onRetry={() => list.refetch()}
          />
        ) : (
          <p role="status" className="py-2 text-sm text-batu">Memuat status gunung api…</p>
        )}
      </div>
    </div>
  )
}

function Problem({ title, body, onRetry }: { title: string; body: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="rounded-panel border border-garis-kuat bg-kertas p-5">
      <p className="font-semibold">{title}</p>
      <p className="mt-1 text-sm text-batu">{body}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        {onRetry ? (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-1.5 rounded-kontrol bg-nila px-3 py-2 text-sm font-semibold text-kertas hover:bg-nila-tua"
          >
            <RotateCw className="size-4" aria-hidden="true" />
            Coba lagi
          </button>
        ) : (
          <Link to="/" className="rounded-kontrol px-3 py-2 text-sm font-semibold text-nila hover:bg-nila-muda">
            Lihat semua gunung
          </Link>
        )}
      </div>
    </div>
  )
}
