import { useEffect, useMemo, useRef, useState, type ReactNode, type RefObject } from "react"
import { AnimatedBeam } from "@/components/magicui/animated-beam"
import { loadMarket, type Market } from "@/lib/market"
import { canAnimate } from "@/lib/motion"
import { loadSurcharge, type Surcharge } from "@/lib/surcharge"

export interface LagExample {
  month: string // 걸프연안 월평균이 가장 크게 오른 달
  pct: number
  stage: number // 그 달 발권분 단계
  next: { month: string; stage: number } | null
  cap: { month: string; stage: number } | null
}

const prevMonth = (m: string) => {
  const [y, mo] = m.split("-").map(Number)
  return mo === 1 ? `${y - 1}-12` : `${y}-${String(mo - 1).padStart(2, "0")}`
}

// 2026년 걸프연안 월평균의 전월 대비 최대 상승월과, 그 뒤 발권월 단계가 따라가는 경로
export function lagExample(market: Market, surcharge: Surcharge): LagExample | null {
  const sums = new Map<string, { s: number; n: number }>()
  for (const [d, v] of market.series.jet_usd_bbl) {
    const m = d.slice(0, 7)
    const a = sums.get(m) ?? { s: 0, n: 0 }
    sums.set(m, { s: a.s + v, n: a.n + 1 })
  }
  const avg = (m: string) => {
    const a = sums.get(m)
    return a && a.n >= 5 ? a.s / a.n : null
  }
  let best: { month: string; pct: number } | null = null
  for (const m of [...sums.keys()].filter((k) => k.startsWith("2026")).sort()) {
    const cur = avg(m)
    const prev = avg(prevMonth(m))
    if (cur === null || prev === null) continue
    const pct = (cur / prev - 1) * 100
    if (!best || pct > best.pct) best = { month: m, pct }
  }
  if (!best || best.pct <= 0) return null
  const months = [...surcharge.months].sort((a, b) => a.month.localeCompare(b.month))
  const i = months.findIndex((m) => m.month === best.month)
  if (i < 0) return null
  const max = surcharge.rule.max_stage
  const after = months.slice(i + 1)
  const cap = after.find((m) => m.stage >= max) ?? null
  return {
    month: best.month,
    pct: best.pct,
    stage: months[i].stage,
    next: after[0] ? { month: after[0].month, stage: after[0].stage } : null,
    cap: cap ? { month: cap.month, stage: cap.stage } : null,
  }
}

function Node({ nodeRef, title, sub }: { nodeRef: RefObject<HTMLDivElement | null>; title: string; sub: ReactNode }) {
  return (
    <div ref={nodeRef} className="relative z-10 w-full rounded-lg border border-line bg-panel px-3 py-2 text-center sm:w-48">
      <div className="text-sm font-medium text-ink">{title}</div>
      <div className="mt-0.5 text-[0.7rem] text-dim">{sub}</div>
    </div>
  )
}

export function LagRoute() {
  const [market, setMarket] = useState<Market | null | undefined>(undefined)
  const [surcharge, setSurcharge] = useState<Surcharge | null | undefined>(undefined)
  const box = useRef<HTMLDivElement>(null)
  const a = useRef<HTMLDivElement>(null)
  const b = useRef<HTMLDivElement>(null)
  const c = useRef<HTMLDivElement>(null)
  // 빔은 브라우저가 크기 감시를 지원하고 동작 줄이기가 꺼져 있을 때만
  const beams = useMemo(() => canAnimate() && typeof window.ResizeObserver !== "undefined", [])

  useEffect(() => {
    let alive = true
    loadMarket().then((m) => alive && setMarket(m))
    loadSurcharge().then((s) => alive && setSurcharge(s))
    return () => {
      alive = false
    }
  }, [])

  const ex = market && surcharge ? lagExample(market, surcharge) : null
  const mo = (m: string) => Number(m.slice(5, 7))
  const w2 = ex ? mo(prevMonth(prevMonth(ex.month))) : 0
  const w1 = ex ? mo(prevMonth(ex.month)) : 0

  return (
    <section className="mx-auto max-w-6xl px-4 pt-12" aria-labelledby="route-title">
      <h2 id="route-title" className="text-lg font-semibold">항로 — 할증료가 늦게 따라오는 이유</h2>
      <div ref={box} className="relative mt-4 flex flex-col items-center gap-6 sm:flex-row sm:justify-between">
        <Node nodeRef={a} title="가격 관측 창" sub="전전월 16일~전월 15일 MOPS 평균" />
        {!beams && <span aria-hidden className="text-dim sm:hidden">↓</span>}
        <Node nodeRef={b} title="발권월 단계" sub="그 달 발권하는 표의 할증료" />
        {!beams && <span aria-hidden className="text-dim sm:hidden">↓</span>}
        <Node nodeRef={c} title="탑승월" sub="발권 뒤 평균 약 1.6개월" />
        {beams && (
          <>
            <AnimatedBeam containerRef={box} fromRef={a} toRef={b} pathColor="#64748b" pathOpacity={0.35} gradientStartColor="#5eead4" gradientStopColor="#fbbf24" duration={4} />
            <AnimatedBeam containerRef={box} fromRef={b} toRef={c} pathColor="#64748b" pathOpacity={0.35} gradientStartColor="#fbbf24" gradientStopColor="#5eead4" duration={4} delay={1} />
          </>
        )}
        {!beams && <div aria-hidden className="absolute left-0 right-0 top-1/2 -z-0 hidden border-t border-dashed border-line sm:block" />}
      </div>
      <p className="mt-4 text-sm leading-relaxed text-ink">
        할증료 단계는 표를 산 달(발권월)로 정해지고, 그 단계를 정하는 가격은 전전월 16일~전월 15일 평균이다. 여기에 발권에서 탑승까지
        평균 약 1.6개월이 더해져, 급등 직후 몇 달은 이미 오른 연료비를 할증료가 따라오지 못한다. 반대로 급락하면 할증료가 지금 유가보다 높은 단계에 한동안 머문다.
      </p>
      {ex && (
        <p data-testid="lag-example" className="mt-2 rounded border border-amber/30 bg-amber/5 px-3 py-2 text-sm leading-relaxed text-ink">
          {`2026년 예: ${ex.month} 걸프연안 항공유 월평균이 전월보다 +${Math.round(ex.pct)}% 뛰었지만, ${mo(ex.month)}월 발권분은 ${w2}~${w1}월 가격으로 정해져 ${ex.stage}단계였다`}
          {ex.next && ` → ${ex.next.month} ${ex.next.stage}단계`}
          {ex.cap && ex.cap.month !== ex.next?.month && ` → ${ex.cap.month} ${ex.cap.stage}단계(천장)`}
          {ex.cap && ex.cap.month === ex.next?.month && "(천장)"}
          {". 그 사이 이미 발권된 표는 오르기 전 할증료로 탑승한다."}
        </p>
      )}
      <p className="mt-2 text-[0.7rem] text-dim">
        발권→탑승 평균 약 1.6개월: 팀 조사 D(LCC 4사 DART 선수금으로 역산). 단계·금액: 제주항공 유류할증료 공지. 월평균: EIA 걸프연안 현물.
      </p>
    </section>
  )
}
