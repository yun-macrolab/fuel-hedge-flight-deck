import { IATA_MONITOR_URL } from "@/lib/copy"
import { fmtNumber, fmtSigned } from "@/lib/format"
import type { Iata } from "@/lib/iata"

// 스위치가 꺼져 있으면(iata=null) 링크 카드만. 켜져 있으면 주간 전 세계 평균과 전주 대비 변화를 함께
export function IataCard({ iata }: { iata: Iata | null }) {
  return (
    <section className="mx-auto max-w-6xl px-4 py-6">
      <div className="rounded-lg border border-line bg-panel px-4 py-4">
        {iata && (
          <div className="mb-3">
            <p className="text-xs text-dim">IATA 주간 항공유 가격 · 전 세계 평균</p>
            <p className="mt-1 font-mono text-lg text-ink">
              <span>{`$${fmtNumber(iata.global_usd_bbl, 2)}`}</span>
              <span className="ml-1 text-xs text-dim">/bbl</span>
              <span className={`ml-3 text-sm ${iata.wow_pct < 0 ? "text-down" : "text-up"}`}>{`${fmtSigned(iata.wow_pct, 1)}%`}</span>
              <span className="ml-1 text-xs text-dim">전주 대비</span>
            </p>
            <p className="mt-1 text-[0.7rem] text-dim">{`${iata.retrieved} 조회 · ${iata.source}`}</p>
          </div>
        )}
        <a
          href={IATA_MONITOR_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="block rounded transition-colors hover:text-mint focus-visible:outline-2 focus-visible:outline-mint"
        >
          <span className="text-sm font-medium text-ink">지역별 항공유 주간 가격 — IATA Jet Fuel Price Monitor</span>
          <span className="mt-1 block text-xs text-dim">IATA 사이트가 새 탭에서 열립니다 ↗</span>
        </a>
      </div>
    </section>
  )
}
