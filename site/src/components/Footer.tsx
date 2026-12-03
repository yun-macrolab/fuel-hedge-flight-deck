import { DISCLAIMER } from "@/lib/copy"
import type { Market } from "@/lib/market"

// market.json을 못 읽었을 때도 출처는 보이게
const FALLBACK_SOURCES = [
  { name: "U.S. Energy Information Administration", ids: ["EER_EPJK_PF4_RGC_DPG", "RBRTE", "RWTC"], retrieved: "" },
  { name: "Federal Reserve Board, H.10", ids: ["RXI_N.B.KO"], retrieved: "" },
]

// 시뮬레이터·설명 섹션의 공개 자료
const EXPLAINER_SOURCES = [
  { label: "EIA 단기 에너지 전망(STEO) 2026년 11월호 — 시뮬레이터 선도경로", url: "https://www.eia.gov/outlooks/steo/" },
  { label: "제주항공 DART 분기·반기 보고서(항공유 매입액) — 2026 재현", url: "https://dart.fss.or.kr/" },
  { label: "항공정보포털 운송 통계(노선별·항공사별 여객) — 2026 재현", url: "https://www.airportal.go.kr/stats/transport/dailyRoute.do" },
  { label: "제주항공 유류할증료 공지(발권월별 금액) — 고도계·2026 재현", url: "https://www.jejuair.net/ko/customerServiceCenter/noticeDetail.do" },
]

export function Footer({ market, simVersion }: { market: Market | null; simVersion?: string }) {
  const sources = Array.isArray(market?.sources) && market.sources.length > 0 ? market.sources : FALLBACK_SOURCES
  return (
    <footer className="mt-8 border-t border-line px-4 py-8 text-xs leading-relaxed text-dim">
      <div className="mx-auto max-w-6xl space-y-3">
        <p className="text-sm text-ink">{DISCLAIMER}</p>
        <div>
          <p className="font-medium text-ink">데이터 출처</p>
          <ul className="mt-1 space-y-0.5">
            {sources.map((s) => (
              <li key={s.name} className="break-words">
                {s.name} ({s.ids.join(", ")}){s.retrieved && ` · ${s.retrieved} 조회`}
              </li>
            ))}
          </ul>
          <ul className="mt-1 space-y-0.5">
            {EXPLAINER_SOURCES.map((s) => (
              <li key={s.url} className="break-words">
                <a href={s.url} target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
                  {s.label}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <p>
          TradingView Lightweight Charts™ Copyright (c) 2025 TradingView, Inc.{" "}
          <a href="https://www.tradingview.com/" target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
            tradingview.com
          </a>
        </p>
        <p>HYFE 파생팀 FICC 피치북(2026.12, 3인)에서 출발 · 본인 역할: 모델·시나리오·가격·취합</p>
        {simVersion && <p>{`시뮬레이터 판 ${simVersion} — 모델 가정을 바꿀 때만 새 판으로 다시 계산(시세만 매주 갱신)`}</p>}
      </div>
    </footer>
  )
}
