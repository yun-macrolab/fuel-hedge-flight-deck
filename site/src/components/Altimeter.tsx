import { useEffect, useState } from "react"
import { DepartureBoard, type BoardColumn, type BoardRow } from "@/components/board/DepartureBoard"
import { fmtNumber } from "@/lib/format"
import { kstMonth, loadSurcharge, type Surcharge, type SurchargeMonth } from "@/lib/surcharge"

const COLUMNS: BoardColumn[] = [
  { key: "month", label: "발권월", chars: 7 },
  { key: "stage", label: "단계", chars: 2, align: "right" },
  { key: "z1", label: "1구간", chars: 4, align: "right", phone: "hide" },
  { key: "z6", label: "6구간", chars: 4, align: "right", phone: "hide" },
  { key: "range", label: "금액", chars: 8, phone: "only" },
  { key: "note", label: "비고", chars: 5 },
]

function boardRows(months: SurchargeMonth[], shownMonth: string, max: number): BoardRow[] {
  const all = [...months].sort((a, b) => a.month.localeCompare(b.month))
  return all
    .map((m, i) => ({ m, prev: all[i - 1] }))
    .filter(({ m }) => m.month.startsWith("2026"))
    .map(({ m, prev }) => {
      const d = prev ? m.stage - prev.stage : 0
      const isCap = m.stage >= max
      const isNow = m.month === shownMonth
      const note = isCap ? "CAP" : isNow ? "NOW" : d > 0 ? `▲+${d}` : d < 0 ? `▼−${-d}` : ""
      const status: BoardRow["status"] = isCap ? "cap" : isNow ? "now" : d > 0 ? "up" : d < 0 ? "down" : undefined
      const z1 = m.zone_usd[0]
      const z6 = m.zone_usd[5]
      return {
        id: m.month,
        status,
        cells: { month: m.month, stage: String(m.stage).padStart(2, "0"), z1: `$${z1}`, z6: `$${z6}`, range: `$${z1}~${z6}`, note },
      }
    })
}

// 반원 계기판: 왼쪽 0단계, 오른쪽 33단계(천장)
function Gauge({ stage, max }: { stage: number; max: number }) {
  const cx = 110, cy = 105, r = 88
  const pt = (s: number, rr: number) => {
    const a = Math.PI * (1 - s / max)
    return [cx + rr * Math.cos(a), cy - rr * Math.sin(a)] as const
  }
  const [nx, ny] = pt(stage, r - 14)
  const ticks = Array.from({ length: max / 3 + 1 }, (_, i) => i * 3)
  return (
    <svg viewBox="0 0 220 125" role="img" aria-label={`유류할증료 ${stage}단계(최대 ${max}단계)`} className="mx-auto h-auto w-full max-w-xs">
      <path d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}`} fill="none" className="stroke-line" strokeWidth={10} />
      <path
        d={`M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${pt(stage, r)[0]} ${pt(stage, r)[1]}`}
        fill="none"
        className={stage >= max ? "stroke-amber" : "stroke-mint"}
        strokeWidth={10}
      />
      {ticks.map((t) => {
        const [x1, y1] = pt(t, r + 7)
        const [x2, y2] = pt(t, r + 12)
        return <line key={t} x1={x1} y1={y1} x2={x2} y2={y2} className={t === max ? "stroke-amber" : "stroke-dim"} strokeWidth={t === max ? 2 : 1} />
      })}
      <line x1={cx} y1={cy} x2={nx} y2={ny} className="stroke-ink" strokeWidth={2.5} strokeLinecap="round" />
      <circle cx={cx} cy={cy} r={4} className="fill-ink" />
      <text x={cx - r} y={cy + 16} textAnchor="middle" className="fill-dim text-[10px]">0</text>
      <text x={cx + r} y={cy + 16} textAnchor="middle" className="fill-amber text-[10px]">{`${max} 천장`}</text>
      <text x={cx} y={cy - 30} textAnchor="middle" className="fill-ink font-mono text-[26px]">{stage}</text>
      <text x={cx} y={cy - 14} textAnchor="middle" className="fill-dim text-[9px]">단계</text>
    </svg>
  )
}

export function Altimeter({ today = new Date() }: { today?: Date }) {
  const [data, setData] = useState<Surcharge | null | undefined>(undefined)
  useEffect(() => {
    let alive = true
    loadSurcharge().then((d) => {
      if (alive) setData(d)
    })
    return () => {
      alive = false
    }
  }, [])

  let body
  if (data === undefined) body = <p className="text-sm text-dim">할증료 자료 불러오는 중…</p>
  else if (data === null) body = <p className="text-sm text-amber">할증료 자료를 불러오지 못했습니다</p>
  else {
    const thisMonth = kstMonth(today)
    const current = data.months.find((m) => m.month === thisMonth)
    const shown = current ?? data.months.find((m) => m.month === data.latest) ?? data.months[data.months.length - 1]
    const max = data.rule.max_stage
    const label = current ? `이번 달 발권분 ${shown.stage}단계` : `최신 공지 ${shown.month} · ${shown.stage}단계`
    body = (
      <div className="grid gap-6 sm:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] sm:items-start">
        <div className="space-y-2 text-center sm:text-left">
          <Gauge stage={shown.stage} max={max} />
          <p className="font-mono text-lg text-ink">{label}</p>
          <p className="text-xs text-dim">
            {`국제선(한국 출발) 1구간 $${shown.zone_usd[0]} ~ 6구간 $${shown.zone_usd[5]} · 국내선 ${fmtNumber(shown.dom_krw_net, 0)}원(공급가액) · `}
            <a href={shown.notice} target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
              제주항공 공지 ↗
            </a>
          </p>
          <p className="text-xs text-dim">
            {`싱가포르 항공유(MOPS) 월평균 ${data.rule.start_cents}¢/gal부터 ${data.rule.step_cents}¢마다 1단계, 최대 ${max}단계(${data.rule.start_cents + data.rule.step_cents * (max - 1)}¢/gal ≈ $${data.rule.cap_usd_bbl}/bbl가 천장). 가격 관측 창은 ${data.rule.window}.`}
          </p>
        </div>
        <DepartureBoard
          title="DEPARTURES · 유류할증료(한국 출발)"
          columns={COLUMNS}
          rows={boardRows(data.months, shown.month, max)}
          caption="2026년 발권월별 공지 금액(USD/편도). CAP = 33단계 천장, NOW = 지금 표시 중인 달, ▲▼ = 전월 대비 단계 변화"
        />
      </div>
    )
  }

  return (
    <section className="mx-auto max-w-6xl px-4 pt-12" aria-labelledby="altimeter-title">
      <h2 id="altimeter-title" className="text-lg font-semibold">고도계 — 유류할증료 단계</h2>
      <p className="mt-1 text-xs text-dim">제주항공 국제선 유류할증료는 발권한 달의 단계로 정해지고, 33단계에서 더 오르지 않는다.</p>
      <div className="mt-4">{body}</div>
    </section>
  )
}
