import { AshDirection } from '../../../components/AshDirection'
import {
  BellRing,
  ChevronLeft,
  ExternalLink,
  LocateFixed,
  TriangleAlert,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Attribution, VolcanoDetail } from '../../../api/types'
import { FotoGunung } from '../../../components/FotoGunung'
import { kreditFoto, teksKredit } from '../../../lib/fotoGunung'
import { LevelBlock } from '../../../components/LevelBadge'
import { SourceBadge } from '../../../components/SourceBadge'
import { VerbatimText } from '../../../components/VerbatimText'
import {
  formatTanggal,
  formatTanggalZona,
  formatWaktu,
} from '../../../lib/time'
import { ZONE_COLOR } from '../../../components/map/colors'

type Props = {
  volcano: VolcanoDetail
  attribution: Attribution | null
  simulated: boolean
  /** Peta di HP disisipkan setelah rekomendasi. */
  mapSlot?: ReactNode
  /** Kelas untuk pita kepala gelap supaya bisa selebar panel. */
  bandClassName?: string
}

/** Warna titik untuk kode penerbangan VONA; teks kodenya tetap ditampilkan apa adanya. */
const VONA_DOT: Record<string, string> = {
  GREEN: '#2f8f46',
  YELLOW: '#e0b100',
  ORANGE: '#e3701b',
  RED: '#c01f1f',
}

export function VolcanoDetailPanel({
  volcano: v,
  attribution,
  simulated,
  mapSlot,
  bandClassName = '',
}: Props) {
  const var_ = v.var_latest
  const zone = v.official_zone
  const mismatch = attribution?.stale ? null : v.zone_mismatch
  const kredit = kreditFoto(v.code)

  return (
    <article aria-labelledby="judul-gunung">
      <div className={`detail-status bg-navy text-kertas ${bandClassName}`}>
        <Link
          to="/"
          className="nav-option inline-flex -ml-2 gap-1 rounded-kontrol px-2 py-2 text-sm font-semibold text-kertas/80 hover:bg-kertas/10 hover:text-kertas"
        >
          <ChevronLeft className="size-4" aria-hidden="true" />
          Semua gunung
        </Link>

        <figure className="detail-foto">
          <FotoGunung code={v.code} name={v.name} />
          {kredit && (
            <figcaption>
              <a href={kredit.sumber} target="_blank" rel="noreferrer">
                {teksKredit(kredit)}
                <span className="sr-only"> (membuka Wikimedia Commons)</span>
              </a>
            </figcaption>
          )}
        </figure>

        <header className="mt-4 flex items-start gap-4">
          <LevelBlock level={v.level} size="lg" />
          <div className="min-w-0 pt-0.5">
            <h1
              id="judul-gunung"
              className="text-[28px] leading-tight font-bold tracking-[-0.02em]"
            >
              {v.name}
            </h1>
            <p className="mt-1 text-[17px] font-semibold">{v.level_text}</p>
            <p className="mt-0.5 text-sm text-kertas/70">
              Laporan terakhir{' '}
              <span className="tabular">{formatTanggal(v.status_since)}</span>
              {v.province && <>. {v.province}</>}
            </p>
          </div>
        </header>
      </div>

      {mismatch && var_ && (
        <div role="alert" className="mt-6 rounded-panel bg-berubah-muda p-4">
          <p className="flex items-start gap-2 font-semibold text-berubah-tua">
            <TriangleAlert
              className="mt-0.5 size-[18px] shrink-0"
              aria-hidden="true"
            />
            Rekomendasi terbaru (VAR {formatWaktu(var_.issued_at)}) berbeda
            dengan zona di peta. Ikuti rekomendasi terbaru.
          </p>
          <div className="mt-2 space-y-2 pl-[26px] text-sm leading-relaxed text-berubah-tua">
            <p>
              Laporan VAR terbaru menyebut radius{' '}
              <strong>{mismatch.var_radius_km} km</strong> (teks lengkap
              di bawah).
              {zone && (
                <>
                  {' '}
                  Zona di peta (ditetapkan {formatTanggalZona(zone.TIM)}) masih
                  memakai radius{' '}
                  <strong>{mismatch.zone_radius_km} km</strong>, dengan
                  keterangan:
                </>
              )}
            </p>
            {zone && (
              <p className="teks-verbatim border-t border-berubah/30 pt-2">
                {zone.REKOM}
              </p>
            )}
          </div>
        </div>
      )}

      <SourceBadge
        className="mt-5"
        attribution={attribution}
        simulated={simulated}
        issuedAt={var_?.issued_at}
        issuedLabel="Laporan aktivitas terbit"
      />

      {(zone?.RADUM != null || mismatch) && (
        <div className="volcano-summary">
          <strong>
            {mismatch?.var_radius_km ?? zone!.RADUM! / 1000}
            <span className="ml-1 text-xl">km</span>
          </strong>
          <div>
            <h2 className="text-base font-extrabold">Radius pada sumber</h2>
            <p>
              {mismatch
                ? 'Laporan aktivitas terbaru'
                : `Zona per ${formatTanggalZona(zone!.TIM)}`}
            </p>
          </div>
        </div>
      )}

      {var_ && (
        <section
          aria-labelledby="judul-rekomendasi"
          className="report-section mt-5"
        >
          <h2 id="judul-rekomendasi" className="text-[15px] font-bold">
            Rekomendasi PVMBG
          </h2>
          <VerbatimText className="mt-3" text={var_.recommendation} />
          <p className="tabular mt-2 text-[13px] text-batu">
            Dari laporan VAR terbit {formatWaktu(var_.issued_at)}, nomor{' '}
            {var_.noticenumber}.
          </p>
        </section>
      )}

      {mapSlot}

      {zone && (
        <section aria-labelledby="judul-zona" className="report-section mt-4">
          <h2
            id="judul-zona"
            className="flex items-center gap-2 text-[15px] font-bold"
          >
            <ZoneSwatch color={ZONE_COLOR} />
            Zona Rekomendasi PVMBG per {formatTanggalZona(zone.TIM)}
          </h2>
          <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
            {zone.RADUM != null && (
              <>
                <dt className="text-batu">Radius</dt>
                <dd className="tabular font-semibold">
                  {zone.RADUM / 1000} km
                </dd>
              </>
            )}
            <dt className="text-batu">Nama objek</dt>
            <dd>{zone.NAMOBJ}</dd>
          </dl>
          {zone.REKOM !== var_?.recommendation && !mismatch && (
            <p className="teks-verbatim mt-2 text-sm leading-relaxed">
              {zone.REKOM}
            </p>
          )}
          <p className="mt-2 text-[13px] text-batu">
            Garis putus-putus di peta. Tanggal zona bisa lebih lama dari laporan
            VAR terbaru.
          </p>
        </section>
      )}

      {var_ && (var_.visual || var_.seismic) && (
        <section
          aria-labelledby="judul-pengamatan"
          className="report-section mt-4"
        >
          <h2 id="judul-pengamatan" className="text-[15px] font-bold">
            Hasil pengamatan
          </h2>
          {var_.period && (
            <p className="mt-1 text-[13px] text-batu">{var_.period}</p>
          )}
          <dl className="mt-3 space-y-3 text-[15px] leading-relaxed">
            {var_.visual && (
              <div>
                <dt className="text-[13px] font-semibold text-batu">Visual</dt>
                <dd className="teks-verbatim">{var_.visual}</dd>
              </div>
            )}
            {var_.seismic && (
              <div>
                <dt className="text-[13px] font-semibold text-batu">
                  Kegempaan
                </dt>
                <dd className="teks-verbatim">{var_.seismic}</dd>
              </div>
            )}
          </dl>
        </section>
      )}

      {v.ven_latest && (
        <section aria-labelledby="judul-ven" className="report-section mt-4">
          <h2 id="judul-ven" className="text-[15px] font-bold">
            Informasi letusan (VEN)
          </h2>
          <p className="tabular mt-1 text-[13px] text-batu">
            Terbit {formatWaktu(v.ven_latest.issued_at)}
          </p>
          <VerbatimText className="mt-2" text={v.ven_latest.text} />
        </section>
      )}

      {v.vona_latest && (
        <section aria-labelledby="judul-vona" className="report-section mt-4">
          <h2 id="judul-vona" className="text-[15px] font-bold">
            Peringatan penerbangan (VONA)
          </h2>
          <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px] text-batu">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-garis-kuat bg-kertas px-2.5 py-0.5 text-[12.5px] font-bold tracking-wide text-basal">
              <span
                aria-hidden="true"
                className="size-2 rounded-full"
                style={{
                  background:
                    VONA_DOT[v.vona_latest.color_code.toUpperCase()] ??
                    'var(--color-batu)',
                }}
              />
              {v.vona_latest.color_code}
            </span>
            <span className="tabular">
              Terbit {formatWaktu(v.vona_latest.issued_at)}
            </span>
          </p>
          <AshDirection source={v.vona_latest.ash_direction} />
          <p
            className="teks-verbatim mt-2 text-[15px] leading-relaxed"
            lang="en"
          >
            {v.vona_latest.text}
          </p>
        </section>
      )}

      <div className="mt-8 grid gap-2 sm:grid-cols-2">
        <Link to="/lokasi" className="btn">
          <LocateFixed className="size-4" aria-hidden="true" />
          Cek lokasi saya
        </Link>
        <Link to="/langganan" className="btn-secondary">
          <BellRing className="size-4" aria-hidden="true" />
          Langganan kabar
        </Link>
      </div>
      <a
        href={var_?.url ?? v.magma_url}
        target="_blank"
        rel="noopener noreferrer"
        className="text-action mt-3 inline-flex gap-1.5 underline-offset-4 hover:underline"
      >
        Baca laporan lengkap di MAGMA Indonesia
        <ExternalLink className="size-3.5" aria-hidden="true" />
        <span className="sr-only">(membuka tab baru)</span>
      </a>
    </article>
  )
}

function ZoneSwatch({ color }: { color: string }) {
  return (
    <svg
      width="22"
      height="12"
      viewBox="0 0 22 12"
      aria-hidden="true"
      className="shrink-0"
    >
      <rect
        x="1"
        y="1"
        width="20"
        height="10"
        rx="2"
        fill={color}
        fillOpacity="0.16"
        stroke={color}
        strokeWidth="2"
        strokeDasharray="4 2.5"
      />
    </svg>
  )
}
