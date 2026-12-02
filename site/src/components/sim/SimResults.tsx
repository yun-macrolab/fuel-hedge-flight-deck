import type { ReactNode } from "react"
import { NumberTicker } from "@/components/magicui/number-ticker"
import { fmtNumber } from "@/lib/format"
import { TICKER_SPRING } from "@/lib/motion"
import type { SimResult, SimScenario, Structure } from "@/lib/sim"
import { fmtEok, fmtPct, fmtSignedEok } from "./fmt"
import { SimHistogram } from "./SimHistogram"

function Num({ value, unit, animate }: { value: number; unit: string; animate: boolean }) {
  const v = Math.round(value)
  return (
    <span className="whitespace-nowrap font-mono text-2xl text-ink sm:text-3xl">
      {animate ? (
        <NumberTicker value={v} {...TICKER_SPRING} aria-label={fmtNumber(v, 0)} className="tracking-normal text-ink dark:text-ink" />
      ) : (
        <span className="tabular-nums">{fmtNumber(v, 0)}</span>
      )}
      <span className="ml-1 text-sm text-dim">{unit}</span>
    </span>
  )
}

function Tile({ label, children, sub }: { label: string; children: ReactNode; sub?: ReactNode }) {
  return (
    <div role="group" aria-label={label} className="min-w-0 rounded-lg border border-line bg-panel/80 p-3">
      <div className="text-xs text-dim">{label}</div>
      <div className="mt-1">{children}</div>
      {sub && <div className="mt-1 text-[0.7rem] text-dim">{sub}</div>}
    </div>
  )
}

function Cost({ structure, r }: { structure: Structure; r: SimResult }) {
  if (structure === "none") return <p className="font-mono text-2xl text-ink">—</p>
  if (structure === "A") return <p className="font-mono text-lg text-ink">{`선지급 ${fmtEok(r.premium)}`}</p>
  const pay = `최대 지급 ${fmtEok(r.put_pay_max)} · 평균 지급 ${fmtEok(r.put_pay_mean)}`
  if (!r.zero_cost)
    return (
      <div className="space-y-0.5">
        <p className="font-mono text-base text-amber">{`제로코스트 아님: 선지급 ${fmtEok(r.premium)}`}</p>
        <p className="text-xs text-ink">{pay}</p>
      </div>
    )
  return <p className="font-mono text-sm text-ink">{r.premium > 0 ? `${pay} · 선지급 ${fmtEok(r.premium)}` : pay}</p>
}

const NAME: Record<Structure, string> = { A: "A안", B: "B안", none: "헤지 없음" }

export function SimResults({ data, structure, ids, threshold, animate, nPaths }: {
  data: SimScenario | null | undefined
  structure: Structure
  ids: { A: string; B: string }
  threshold: number
  animate: boolean
  nPaths: number
}) {
  if (data === undefined) return <p className="py-10 text-center text-sm text-dim">시나리오 불러오는 중…</p>
  if (data === null) return <p className="py-10 text-center text-sm text-amber">이 시나리오 자료를 불러오지 못했습니다</p>
  const none = data.results.none
  const selId = structure === "none" ? "none" : ids[structure]
  const r = data.results[selId]
  const a = data.results[ids.A]
  const b = data.results[ids.B]
  if (!none || !r) return <p className="py-10 text-center text-sm text-amber">이 조합의 자료가 판에 없습니다</p>
  const th = String(threshold)
  return (
    <div className="space-y-3">
      <p className="text-[0.7rem] leading-relaxed text-dim">
        {`값: 2027년 2월~2028년 1월 급유분 순연료비(연료비 − 유류할증료 회수 + 헤지 비용 − 헤지 수취)가 예산을 넘는 금액, 경로 ${fmtNumber(nPaths, 0)}개 기준`}
      </p>
      <div className="grid grid-cols-2 gap-2">
        <Tile label="P95 초과 비용" sub={structure === "none" ? "20년에 한 번꼴로 넘는 수준" : `헤지 없음 ${fmtEok(none.p95)} → ${fmtSignedEok(r.p95 - none.p95)}`}>
          <Num value={r.p95} unit="억" animate={animate} />
        </Tile>
        <Tile label={`${fmtNumber(threshold, 0)}억 초과 확률`} sub={structure === "none" ? undefined : `헤지 없음 ${fmtPct(none.exceed[th] ?? 0)}`}>
          <span className="font-mono text-2xl text-ink sm:text-3xl">{fmtPct(r.exceed[th] ?? 0)}</span>
        </Tile>
        <Tile label="비용">
          <Cost structure={structure} r={r} />
        </Tile>
        <Tile label="평균 수취" sub={structure === "none" ? undefined : `갭 커버 최대 ${fmtEok(r.receipt_max)}(① 콜 제외)`}>
          <Num value={r.receipt_mean} unit="억" animate={animate} />
        </Tile>
      </div>
      <p className="flex flex-wrap gap-x-2 text-xs text-dim">
        <span>같은 시나리오에서 —</span>
        {a && <span className={structure === "A" ? "text-mint" : undefined}>{`A안 P95 ${fmtEok(a.p95)}`}</span>}
        <span>·</span>
        {b && <span className={structure === "B" ? "text-mint" : undefined}>{`B안 P95 ${fmtEok(b.p95)}`}</span>}
        <span>·</span>
        <span className={structure === "none" ? "text-mint" : undefined}>{`헤지 없음 ${fmtEok(none.p95)}`}</span>
      </p>
      <SimHistogram
        edges={data.edges}
        base={none.hist}
        sel={structure === "none" ? null : r.hist}
        threshold={threshold}
        label={`연간 예산 초과 분포: 헤지 없음${structure === "none" ? "" : ` 대비 ${NAME[structure]}`}, P95 ${fmtEok(r.p95)}`}
      />
    </div>
  )
}
