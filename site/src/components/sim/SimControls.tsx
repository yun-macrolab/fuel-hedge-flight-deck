import type { ReactNode } from "react"
import { cn } from "@/lib/utils"
import { fmtNumber } from "@/lib/format"
import type { AxesA, AxesB, ScenarioSel, SimManifest, Structure } from "@/lib/sim"

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)

function Segment<T>({ label, options, value, onChange, format, hint }: {
  label: string
  options: T[]
  value: T
  onChange: (v: T) => void
  format: (v: T) => string
  hint?: ReactNode
}) {
  return (
    <div className="space-y-1">
      <div className="text-xs text-dim">{label}</div>
      <div role="group" aria-label={label} className="flex flex-wrap gap-1">
        {options.map((o) => {
          const on = same(o, value)
          return (
            <button
              key={format(o)}
              type="button"
              aria-pressed={on}
              onClick={() => onChange(o)}
              className={cn(
                "rounded border px-2.5 py-1 font-mono text-xs transition-colors focus-visible:outline-2 focus-visible:outline-mint",
                on ? "border-mint bg-mint/15 text-mint" : "border-line bg-deck text-ink hover:border-dim",
              )}
            >
              {format(o)}
            </button>
          )
        })}
      </div>
      {hint && <p className="text-[0.7rem] text-dim">{hint}</p>}
    </div>
  )
}

const STRUCTURES: { id: Structure; label: string; sub: string }[] = [
  { id: "A", label: "A안", sub: "선지급 콜스프레드" },
  { id: "B", label: "B안", sub: "제로코스트(풋 매도)" },
  { id: "none", label: "헤지 없음", sub: "할증료만" },
]
const VOL_LABEL: Record<number, string> = { 36: "낙관 36%", 53: "기본 53%", 77: "보수 77%" }
const qLabel = (v: number) => `${v === 1 ? "1" : v}×`
const r1Label = (v: number) => `${Math.round(v * 100)}%`
const putLabel = (p: [number, number]) => `${p[0] / 10000}/${p[1] / 10000}만`

export function SimControls(props: {
  manifest: SimManifest
  structure: Structure
  setStructure: (s: Structure) => void
  axesA: AxesA
  setAxesA: (a: AxesA) => void
  axesB: AxesB
  setAxesB: (b: AxesB) => void
  scen: ScenarioSel
  setScen: (s: ScenarioSel) => void
  threshold: number
  setThreshold: (t: number) => void
}) {
  const { manifest: m, structure, axesA, axesB, scen } = props
  const qHint = "1× = 117만 bbl(탑승 4~6월 월 15만, 그 외 9만)"
  const r1Hint = "유류할증료 상한($197.4/bbl) 위를 막는 콜. 팀 권고는 100%"
  return (
    <div className="space-y-5 rounded-lg border border-line bg-panel/80 p-4 backdrop-blur">
      <div role="radiogroup" aria-label="구조" className="grid gap-1 sm:grid-cols-3">
        {STRUCTURES.map((s) => {
          const on = structure === s.id
          return (
            <button
              key={s.id}
              type="button"
              role="radio"
              aria-checked={on}
              onClick={() => props.setStructure(s.id)}
              className={cn(
                "rounded border px-2 py-2 text-xs leading-snug transition-colors focus-visible:outline-2 focus-visible:outline-mint",
                on ? "border-mint bg-mint/15 text-mint" : "border-line bg-deck text-ink hover:border-dim",
              )}
            >
              <span className="block font-medium">{s.label}</span>
              <span className="block text-[0.7rem] break-keep opacity-80">{s.sub}</span>
            </button>
          )
        })}
      </div>

      <div className="space-y-3">
        <p className="font-mono text-[0.7rem] tracking-widest text-mint">자동조종 · 계약 조건</p>
        {structure === "A" && (
          <>
            <Segment label="수량 배율" options={m.axes.A.q_mult} value={axesA.q_mult} onChange={(q_mult) => props.setAxesA({ ...axesA, q_mult })} format={qLabel} hint={qHint} />
            <Segment label="행사가 K1 = 기준선 ×" options={m.axes.A.alpha} value={axesA.alpha} onChange={(alpha) => props.setAxesA({ ...axesA, alpha })} format={(v) => v.toFixed(2)} hint="K1 = min(계수 × 할증료 기준선, 26만원), K2 = min(K1 + 8만원, 26만원)" />
            <Segment label="상한 위 보완 ① $197.4 콜" options={m.axes.A.r1} value={axesA.r1} onChange={(r1) => props.setAxesA({ ...axesA, r1 })} format={r1Label} hint={r1Hint} />
          </>
        )}
        {structure === "B" && (
          <>
            <Segment label="수량 배율" options={m.axes.B.q_mult} value={axesB.q_mult} onChange={(q_mult) => props.setAxesB({ ...axesB, q_mult })} format={qLabel} hint={qHint} />
            <Segment label="풋 매도 행사가" options={m.axes.B.put} value={axesB.put} onChange={(put) => props.setAxesB({ ...axesB, put: [put[0], put[1]] })} format={putLabel} hint="원/bbl. 콜스프레드 K1 계수는 프리미엄이 0이 되도록 계산" />
            <Segment label="상한 위 보완 ① $197.4 콜" options={m.axes.B.r1} value={axesB.r1} onChange={(r1) => props.setAxesB({ ...axesB, r1 })} format={r1Label} hint={r1Hint} />
          </>
        )}
        {structure === "none" && <p className="text-xs text-dim">헤지 없이 유류할증료만으로 연료비를 회수하는 경우</p>}
      </div>

      <div className="space-y-3 border-t border-line pt-4">
        <p className="font-mono text-[0.7rem] tracking-widest text-amber">시나리오</p>
        <Segment label="변동성" options={m.axes.scenario.vol} value={scen.vol} onChange={(vol) => props.setScen({ ...scen, vol })} format={(v) => VOL_LABEL[v] ?? `${v}%`} />
        <Segment label="급등 점프" options={m.axes.scenario.jump} value={scen.jump} onChange={(jump) => props.setScen({ ...scen, jump })} format={(v) => (v ? "있음" : "없음")} />
        <Segment label="아시아 프리미엄" options={m.axes.scenario.premium} value={scen.premium} onChange={(premium) => props.setScen({ ...scen, premium })} format={(v) => `+$${v}`} hint="싱가포르(MOPS)가 미국 걸프연안보다 비싼 폭, $/bbl" />
        <Segment label="임계치" options={m.thresholds} value={props.threshold} onChange={props.setThreshold} format={(v) => `${fmtNumber(v, 0)}억`} />
      </div>
    </div>
  )
}
