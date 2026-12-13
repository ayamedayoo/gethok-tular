import {
  Activity,
  ArrowUpRight,
  CloudOff,
  LocateFixed,
  LoaderCircle,
  RotateCw,
} from 'lucide-react'
import { useCallback } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { useVolcano, useVolcanoes } from '../../api/queries'
import type { VolcanoLevel } from '../../api/types'
import { ApiError } from '../../api/client'
import { PanduanBeranda } from '../../components/Panduan'
import { SourceBadge } from '../../components/SourceBadge'
import { isLevel } from '../../lib/levels'
import { useMediaQuery } from '../../lib/useMediaQuery'
import { Highlights } from './gunung/Highlights'
import { StatusBoard } from './gunung/StatusBoard'
import { VolcanoDetailPanel } from './gunung/VolcanoDetailPanel'
import { VolcanoList } from './gunung/VolcanoList'
import { VolcanoMap } from './gunung/VolcanoMap'

/**
 * Susunan Peta Terang: peta sebagai kepala halaman, lalu kartu dan daftar.
 */
export default function GunungPage() {
  const { code } = useParams()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const desktop = useMediaQuery('(min-width: 1024px)')

  const list = useVolcanoes()
  const detail = useVolcano(code)

  const query = params.get('cari') ?? ''
  const levelParam = Number(params.get('level'))
  const level: VolcanoLevel | null = isLevel(levelParam) ? levelParam : null

  const setParam = useCallback(
    (key: string, value: string | null) =>
      setParams(
        (p) => {
          const next = new URLSearchParams(p)
          if (value) next.set(key, value)
          else next.delete(key)
          return next
        },
        { replace: true },
      ),
    [setParams],
  )

  const select = useCallback(
    (c: string) => navigate(`/gunung/${c}`),
    [navigate],
  )

  const volcanoes = list.data?.data ?? []
  const simulated = Boolean(list.data?.simulated)
  const detailData =
    detail.data && detail.data.data.code === code ? detail.data.data : null

  const map = (
    <VolcanoMap
      volcanoes={volcanoes}
      selectedCode={code ?? null}
      detail={detailData}
      onSelect={select}
      attribution={list.data?.attribution ?? null}
      simulated={simulated}
      compact={!desktop}
      className={'h-full'}
    />
  )
  const mapSlot = null

  let panel
  if (code) {
    if (detailData) {
      panel = (
        <VolcanoDetailPanel
          volcano={detailData}
          attribution={detail.data?.attribution ?? null}
          simulated={Boolean(detail.data?.simulated)}
          mapSlot={mapSlot}
          bandClassName={
            desktop
              ? '-mx-6 -mt-6 px-6 pt-5 pb-6'
              : '-mx-4 -mt-5 px-4 pt-4 pb-6'
          }
        />
      )
    } else if (detail.isError) {
      const notFound =
        detail.error instanceof ApiError && detail.error.status === 404
      panel = (
        <Problem
          primary
          title={
            notFound
              ? 'Gunung tidak ditemukan'
              : 'Detail gunung belum bisa dimuat'
          }
          body={
            notFound
              ? `Tidak ada gunung dengan kode “${code}” di daftar MAGMA Indonesia.`
              : 'Periksa koneksi internet, lalu coba lagi.'
          }
          onRetry={notFound ? undefined : () => detail.refetch()}
        />
      )
    } else {
      panel = <Loading text="Memuat laporan gunung…" />
    }
  } else {
    const bleed = desktop
      ? '-mx-6 -mt-6 px-6 pt-6 pb-6'
      : '-mx-4 -mt-5 px-4 pt-5 pb-6'
    panel = list.data ? (
      <>
        <PanduanBeranda />
        <SourceBadge
          className="mb-5 lg:hidden"
          attribution={list.data.attribution}
          simulated={simulated}
          issuedLabel="Status diperbarui"
        />
        <Link to="/kabar" className="all-hazards lift" data-tur="kabar">
          <span>
            <Activity className="size-6 shrink-0" aria-hidden="true" />
            <span>
              <strong>Kabar kebencanaan</strong>
              <small>Gunung api · Gempa & tsunami · Gerakan tanah</small>
            </span>
          </span>
          <ArrowUpRight className="size-5 shrink-0" aria-hidden="true" />
        </Link>
        <Highlights className="mt-6" volcanoes={volcanoes} />
        <Link to="/lokasi" className="d-primary lift" data-tur="cek-lokasi">
          <LocateFixed className="size-5" aria-hidden="true" />
          Cek lokasi saya
        </Link>
        <div className="mt-8" id="semua-gunung">
          <VolcanoList
            volcanoes={volcanoes}
            query={query}
            onQuery={(q) => setParam('cari', q || null)}
            level={level}
            onLevel={(l) => setParam('level', l ? String(l) : null)}
          />
        </div>
      </>
    ) : (
      <>
        <div className={`bg-basal text-kertas ${bleed}`}>
          <h1 className="text-[28px] leading-tight font-bold tracking-[-0.02em]">
            Status gunung api
          </h1>
          {list.isPending && (
            <p
              role="status"
              className="mt-3 flex items-center gap-2 text-[14px] text-kertas/75"
            >
              <LoaderCircle
                className="size-4 animate-spin"
                aria-hidden="true"
              />
              Memuat status dari MAGMA Indonesia, PVMBG…
            </p>
          )}
        </div>
        {list.isError && (
          <div className="mt-6">
            <Problem
              title="Status gunung api belum bisa dimuat"
              body="Periksa koneksi internet, lalu coba lagi."
              onRetry={() => list.refetch()}
            />
          </div>
        )}
      </>
    )
  }

  return (
    <div className={code ? 'd-page d-detail' : 'd-page'}>
      <div className="d-map" data-tur="peta">
        {map}
        {!code && list.data && (
          <div className="d-levels" data-tur="level">
            <StatusBoard
              compact
              volcanoes={volcanoes}
              updatedAt={list.data.attribution?.source_updated_at ?? null}
              level={level}
              onLevel={(l) => setParam('level', l ? String(l) : null)}
            />
          </div>
        )}
      </div>
      <section
        aria-label={code ? 'Detail gunung' : 'Daftar gunung'}
        className="d-content"
        key={code}
      >
        {panel}
      </section>
    </div>
  )
}

function Loading({ text }: { text: string }) {
  return (
    <p
      role="status"
      className="flex items-center gap-2 py-6 text-[15px] text-batu"
    >
      <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
      {text}
    </p>
  )
}

function Problem({
  title,
  body,
  onRetry,
  primary = false,
}: {
  title: string
  body: string
  onRetry?: () => void
  primary?: boolean
}) {
  const Heading = primary ? 'h1' : 'h2'
  return (
    <div role="alert" className="empty-state">
      <span className="empty-state-icon">
        <CloudOff aria-hidden="true" />
      </span>
      <Heading className="text-xl font-black">{title}</Heading>
      <p className="mt-1 text-sm text-batu">{body}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-1.5 rounded-kontrol bg-nila px-3 py-2 text-sm font-semibold text-kertas hover:bg-nila-tua"
          >
            <RotateCw className="size-4" aria-hidden="true" />
            Coba lagi
          </button>
        )}
        <Link
          to="/"
          className="rounded-kontrol px-3 py-2 text-sm font-semibold text-nila hover:bg-nila-muda"
        >
          Lihat semua gunung
        </Link>
      </div>
    </div>
  )
}
