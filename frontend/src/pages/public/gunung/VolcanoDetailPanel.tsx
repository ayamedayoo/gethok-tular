import { BellRing, ChevronLeft, ExternalLink, LocateFixed, Mountain, TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Attribution, VolcanoDetail } from '../../../api/types'
import { LevelBlock } from '../../../components/LevelBadge'
import { SourceBadge } from '../../../components/SourceBadge'
import { LEVEL_STYLE } from '../../../lib/levels'
import { formatTanggal, formatTanggalZona, formatWaktu } from '../../../lib/time'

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
const VONA_DOT: Record<string, string> = { GREEN: '#2f8f46', YELLOW: '#e0b100', ORANGE: '#e3701b', RED: '#c01f1f' }

export function VolcanoDetailPanel({ volcano: v, attribution, simulated, mapSlot, bandClassName = '' }: Props) {
  const var_ = v.var_latest
  const zone = v.official_zone
  const style = v.level ? LEVEL_STYLE[v.level] : { ring: 'border-garis', soft: 'bg-kertas', hex: '#5b6058' }

  return (
    <article aria-labelledby="judul-gunung">
      <div className={`bg-basal text-kertas ${bandClassName}`}>
        <Link
          to="/"
          className="-ml-2 inline-flex items-center gap-1 rounded-kontrol px-2 py-1.5 text-sm font-semibold text-kertas/80 hover:bg-kertas/10 hover:text-kertas"
        >
          <ChevronLeft className="size-4" aria-hidden="true" />
          Semua gunung
        </Link>

        <header className="mt-4 flex items-start gap-4">
          {v.level ? <LevelBlock level={v.level} size="lg" /> : <Mountain className="size-9 shrink-0" aria-hidden="true" />}
          <div className="min-w-0 pt-0.5">
            <h1 id="judul-gunung" className="text-[28px] leading-tight font-bold tracking-[-0.02em]">
              {v.name}
            </h1>
            <p className="mt-1 text-[17px] font-semibold">{v.level_text}</p>
            <p className="mt-0.5 text-sm text-kertas/70">
              {v.status_since && <>Berlaku sejak <span className="tabular">{formatTanggal(v.status_since)}</span>{v.province && ' · '}</>}
              {v.province}
            </p>
          </div>
        </header>
      </div>

      {v.zone_mismatch && var_ && (
        <div role="alert" className="mt-6 rounded-panel border border-level-3 bg-level-3-muda p-4">
          <p className="flex items-start gap-2 font-semibold text-level-3-teks">
            <TriangleAlert className="mt-0.5 size-[18px] shrink-0" aria-hidden="true" />
            Rekomendasi terbaru {var_.issued_at && `(VAR ${formatWaktu(var_.issued_at)})`} berbeda dengan zona di peta. Ikuti rekomendasi terbaru.
          </p>
          <div className="mt-2 space-y-2 pl-[26px] text-sm leading-relaxed text-level-3-teks">
            <p>
              Laporan VAR terbaru menyebut radius <strong>{v.zone_mismatch.var_radius_km} km</strong> (teks lengkap di bawah).
              {zone && (
                <>
                  {' '}
                  Zona di peta (ditetapkan {formatTanggalZona(zone.TIM)}) masih memakai radius{' '}
                  <strong>{v.zone_mismatch.zone_radius_km} km</strong>, dengan keterangan:
                </>
              )}
            </p>
            {zone && <p className="teks-verbatim border-t border-level-3/40 pt-2">{zone.REKOM}</p>}
          </div>
        </div>
      )}

      {var_ && (
        <section aria-labelledby="judul-rekomendasi" className="mt-6">
          <h2 id="judul-rekomendasi" className="text-[15px] font-bold">
            Rekomendasi PVMBG
          </h2>
          <div className={`mt-2 rounded-panel border p-4 ${style.ring} ${style.soft}`}>
            <p className="teks-verbatim text-[16px] leading-relaxed">{var_.recommendation}</p>
          </div>
          <p className="tabular mt-2 text-[13px] text-batu">
            Laporan VAR {var_.noticenumber}{var_.issued_at && ` · ${formatWaktu(var_.issued_at)}`}
          </p>
        </section>
      )}

      {mapSlot}

      {zone && (
        <section aria-labelledby="judul-zona" className="mt-7">
          <h2 id="judul-zona" className="flex items-center gap-2 text-[15px] font-bold">
            <ZoneSwatch color={style.hex} />
            Zona Rekomendasi PVMBG per {formatTanggalZona(zone.TIM)}
          </h2>
          <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
            {zone.RADUM != null && (
              <>
                <dt className="text-batu">Radius</dt>
                <dd className="tabular font-semibold">{zone.RADUM / 1000} km</dd>
              </>
            )}
            <dt className="text-batu">Nama objek</dt>
            <dd>{zone.NAMOBJ}</dd>
          </dl>
          {zone.REKOM !== var_?.recommendation && !v.zone_mismatch && (
            <p className="teks-verbatim mt-2 text-sm leading-relaxed">{zone.REKOM}</p>
          )}
          <p className="mt-2 text-[13px] text-batu">
            Garis putus-putus di peta. Tanggal zona bisa lebih lama dari laporan VAR terbaru.
          </p>
        </section>
      )}

      {var_ && (var_.visual || var_.seismic) && (
        <section aria-labelledby="judul-pengamatan" className="mt-7">
          <h2 id="judul-pengamatan" className="text-[15px] font-bold">
            Hasil pengamatan
          </h2>
          {var_.period && <p className="mt-1 text-[13px] text-batu">{var_.period}</p>}
          <dl className="mt-3 space-y-3 text-[15px] leading-relaxed">
            {var_.visual && (
              <div>
                <dt className="text-[13px] font-semibold text-batu">Visual</dt>
                <dd className="teks-verbatim">{var_.visual}</dd>
              </div>
            )}
            {var_.seismic && (
              <div>
                <dt className="text-[13px] font-semibold text-batu">Kegempaan</dt>
                <dd className="teks-verbatim">{var_.seismic}</dd>
              </div>
            )}
          </dl>
        </section>
      )}

      {v.ven_latest && (
        <section aria-labelledby="judul-ven" className="mt-7">
          <h2 id="judul-ven" className="text-[15px] font-bold">
            Informasi letusan (VEN)
          </h2>
          <p className="tabular mt-1 text-[13px] text-batu">Terbit {formatWaktu(v.ven_latest.issued_at)}</p>
          <p className="teks-verbatim mt-2 text-[15px] leading-relaxed">{v.ven_latest.text}</p>
        </section>
      )}

      {v.vona_latest && (
        <section aria-labelledby="judul-vona" className="mt-7">
          <h2 id="judul-vona" className="text-[15px] font-bold">
            Peringatan penerbangan (VONA)
          </h2>
          <p className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[13px] text-batu">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-garis-kuat bg-kertas px-2.5 py-0.5 text-[12.5px] font-bold tracking-wide text-basal">
              <span
                aria-hidden="true"
                className="size-2 rounded-full"
                style={{ background: VONA_DOT[v.vona_latest.color_code.toUpperCase()] ?? 'var(--color-batu)' }}
              />
              {v.vona_latest.color_code}
            </span>
            <span className="tabular">Terbit {formatWaktu(v.vona_latest.issued_at)}</span>
            {v.vona_latest.ash_direction && <span>Arah abu: {v.vona_latest.ash_direction}</span>}
          </p>
          <p className="teks-verbatim mt-2 text-[15px] leading-relaxed" lang="en">
            {v.vona_latest.text}
          </p>
        </section>
      )}

      <div className="mt-8 grid gap-2 sm:grid-cols-2">
        <Link
          to="/lokasi"
          className="inline-flex items-center justify-center gap-2 rounded-kontrol bg-nila px-4 py-2.5 text-[15px] font-semibold text-kertas transition-colors duration-150 hover:bg-nila-tua"
        >
          <LocateFixed className="size-4" aria-hidden="true" />
          Cek lokasi saya
        </Link>
        <Link
          to="/langganan"
          className="inline-flex items-center justify-center gap-2 rounded-kontrol border border-garis-kuat bg-kertas px-4 py-2.5 text-[15px] font-semibold transition-colors duration-150 hover:border-batu"
        >
          <BellRing className="size-4" aria-hidden="true" />
          Langganan kabar
        </Link>
      </div>
      <a
        href={var_?.url ?? v.magma_url}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-3 inline-flex items-center gap-1.5 text-sm font-semibold text-nila underline-offset-4 hover:underline"
      >
        Baca laporan lengkap di MAGMA Indonesia
        <ExternalLink className="size-3.5" aria-hidden="true" />
        <span className="sr-only">(membuka tab baru)</span>
      </a>

      <SourceBadge
        className="mt-6"
        attribution={attribution}
        simulated={simulated}
        issuedAt={var_?.issued_at}
        issuedLabel="Laporan VAR terbit"
      />
    </article>
  )
}

function ZoneSwatch({ color }: { color: string }) {
  return (
    <svg width="22" height="12" viewBox="0 0 22 12" aria-hidden="true" className="shrink-0">
      <rect x="1" y="1" width="20" height="10" rx="2" fill={color} fillOpacity="0.16" stroke={color} strokeWidth="2" strokeDasharray="4 2.5" />
    </svg>
  )
}
