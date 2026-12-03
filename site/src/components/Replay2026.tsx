import { useEffect, useState } from "react"
import { DepartureBoard, type BoardColumn, type BoardRow } from "@/components/board/DepartureBoard"
import { fmtNumber } from "@/lib/format"
import { loadReplay, type Replay, type ReplayQuarter } from "@/lib/replay"

const eok = (v: number | null) => (v === null ? "—" : `${fmtNumber(Math.round(v), 0)}억`)

function span(lo: number | null, hi: number | null): string {
  if (lo === null || hi === null) return "—"
  return Math.round(lo) === Math.round(hi) ? eok(hi) : `${eok(lo)}~${eok(hi)}`
}

function range(a: Record<string, number> | null): string {
  if (!a) return "—"
  const vals = Object.values(a)
  return span(Math.min(...vals), Math.max(...vals))
}

const COLUMNS: BoardColumn[] = [
  { key: "q", label: "분기", chars: 4 },
  { key: "fuel", label: "연료비", chars: 6, align: "right" },
  { key: "sur", label: "할증료 수입", chars: 11, align: "right" },
  { key: "gap", label: "남는 갭", chars: 11, align: "right" },
  { key: "fx", label: "환율", chars: 5, align: "right", phone: "hide" },
  { key: "a", label: "A안이었다면(추정)", chars: 10, align: "right" },
  { key: "note", label: "비고", chars: 2 },
]

function rows(qs: ReplayQuarter[]): BoardRow[] {
  return qs.map((q, i) => {
    const prev = qs[i - 1]
    const status: BoardRow["status"] =
      prev && q.gap_hi !== null && prev.gap_hi !== null ? (q.gap_hi > prev.gap_hi ? "up" : q.gap_hi < prev.gap_hi ? "down" : undefined) : undefined
    return {
      id: q.quarter,
      status,
      cells: {
        q: q.quarter, fuel: eok(q.fuel_krw), sur: span(q.surcharge_lo, q.surcharge_hi), gap: span(q.gap_lo, q.gap_hi),
        fx: q.fx_q ? fmtNumber(Math.round(q.fx_q), 0) : "—", a: range(q.a_receipt), note: status === "up" ? "▲" : status === "down" ? "▼" : "",
      },
    }
  })
}

function Bars({ qs }: { qs: ReplayQuarter[] }) {
  const max = Math.max(1, ...qs.map((q) => q.fuel_krw ?? 0))
  const w = (v: number | null) => `${Math.max(0, ((v ?? 0) / max) * 100)}%`
  return (
    <div aria-hidden className="space-y-2">
      {qs.map((q) => (
        <div key={q.quarter} className="grid grid-cols-[3rem_minmax(0,1fr)] items-center gap-2 text-[0.7rem] text-dim">
          <span className="font-mono">{q.quarter}</span>
          <div className="space-y-0.5">
            <div className="h-2 rounded-sm bg-dim/40" style={{ width: w(q.fuel_krw) }} />
            <div className="relative h-2 rounded-sm bg-mint/25" style={{ width: w(q.surcharge_hi) }}>
              <div className="absolute inset-y-0 left-0 rounded-sm bg-mint/70" style={{ width: q.surcharge_hi ? `${((q.surcharge_lo ?? 0) / q.surcharge_hi) * 100}%` : "0%" }} />
            </div>
            <div className="relative h-2 rounded-sm bg-amber/25" style={{ width: w(q.gap_hi) }}>
              <div className="absolute inset-y-0 left-0 rounded-sm bg-amber/70" style={{ width: q.gap_hi ? `${((q.gap_lo ?? 0) / q.gap_hi) * 100}%` : "0%" }} />
            </div>
          </div>
        </div>
      ))}
      <p className="flex flex-wrap gap-x-3 pt-1 text-[0.7rem] text-dim">
        <span><span className="mr-1 inline-block h-2 w-3 rounded-sm bg-dim/40 align-middle" />연료비</span>
        <span><span className="mr-1 inline-block h-2 w-3 rounded-sm bg-mint/70 align-middle" />할증료 수입 추정(진한 칸 하한, 옅은 칸까지 상한)</span>
        <span><span className="mr-1 inline-block h-2 w-3 rounded-sm bg-amber/70 align-middle" />남는 갭(진한 칸 하한, 옅은 칸까지 상한)</span>
      </p>
    </div>
  )
}

export function Replay2026() {
  const [data, setData] = useState<Replay | null | undefined>(undefined)
  useEffect(() => {
    let alive = true
    loadReplay().then((d) => {
      if (alive) setData(d)
    })
    return () => {
      alive = false
    }
  }, [])

  let body
  if (data === undefined) body = <p className="text-sm text-dim">재현 자료 불러오는 중…</p>
  else if (data === null) body = <p className="text-sm text-amber">재현 자료를 불러오지 못했습니다</p>
  else
    body = (
      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] sm:items-start">
          <DepartureBoard
            title="ARRIVALS · 2026 분기 재현"
            columns={COLUMNS}
            rows={rows(data.quarters)}
            caption="억원. 할증료 수입 = 하한(한국 출발 여객만)~상한(한국 도착 여객도 한국 출발 금액). 남는 갭 = 연료비 − 할증료 수입(운임 등 다른 수입으로 메워야 하는 몫). ▲▼ 갭 상한이 전 분기보다 커짐·줄어듦. A안이었다면 = 아시아 프리미엄 +$0~+$40 범위, 선지급 프리미엄 미차감"
          />
          <div className="space-y-3">
            <Bars qs={data.quarters} />
            <p className="text-xs text-ink">
              <span className="mr-1 rounded bg-amber/15 px-1 text-amber">추정</span>
              A안이었다면 받았을 금액은 걸프연안 가격에 아시아 프리미엄 +$0·+$20·+$40을 더한 범위로만 보여 준다. 실제 계약이 있었던 것은 아니다.
            </p>
          </div>
        </div>
        <details className="rounded-lg border border-line bg-panel/80 p-3 text-xs leading-relaxed text-dim">
          <summary className="cursor-pointer text-sm font-medium text-ink">재현의 조건</summary>
          <ol className="mt-2 list-decimal space-y-1.5 pl-5">
            {data.assumptions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ol>
          <ul className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
            {data.sources.map((s) => (
              <li key={s.url}>
                <a href={s.url} target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
                  {s.label} ↗
                </a>
              </li>
            ))}
          </ul>
        </details>
      </div>
    )

  return (
    <section className="mx-auto max-w-6xl px-4 pt-12" aria-labelledby="replay-title">
      <h2 id="replay-title" className="text-lg font-semibold">블랙박스 — 2026년 재현(분기)</h2>
      <p className="mt-1 text-xs text-amber">가정 기반 재현이지 실제 손익 아님 · 공시(DART)·항공사 공지·공개 통계만 사용</p>
      <div className="mt-4">{body}</div>
    </section>
  )
}
