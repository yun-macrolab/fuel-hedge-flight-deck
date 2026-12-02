import type { ReactNode } from "react"
import { NumberTicker } from "@/components/magicui/number-ticker"
import { fmtNumber, fmtSigned, isStale } from "@/lib/format"
import type { Market } from "@/lib/market"
import { canAnimate } from "@/lib/motion"

interface Reading {
  value: number
  digits: number
  unit: string
  prefix?: string
  signed?: boolean
}

// "오래됨" 기준(일). 둘 다 주 1회 공표라 정상 지연이 있다: EIA는 공표 직전 약 9일, H.10은 약 13일.
// 그보다 늦으면 수집이 멈춘 것으로 본다(스펙의 '7일' 취지: 수집 중단 표시).
export const STALE_DAYS = { eia: 10, h10: 14 } as const

interface Item {
  label: string
  hint: string
  date: string | null
  staleDays: number
  readings: Reading[] | null
  note?: string
}

// 원본보다 덜 감쇠된 스프링: 1~2초 안에 정확한 값에 멈추고 넘치지 않는다(감쇠비 약 1.1)
const SPRING = { stiffness: 120, damping: 24 }

function Value({ r, animate }: { r: Reading; animate: boolean }) {
  const unit = <span className="ml-0.5 text-[0.7rem] text-dim">{r.unit}</span>
  if (r.signed) {
    // 부호는 통화 기호 앞에: +$50.87, −$3.20. 부호 있는 값은 정적 숫자로
    const text = fmtSigned(r.value, r.digits)
    const sign = text[0] === "+" || text[0] === "−" ? text[0] : ""
    return (
      <span className="whitespace-nowrap">
        <span className="tabular-nums">{`${sign}${r.prefix ?? ""}${sign ? text.slice(1) : text}`}</span>
        {unit}
      </span>
    )
  }
  const text = fmtNumber(r.value, r.digits)
  return (
    <span className="whitespace-nowrap">
      {r.prefix && <span className="text-dim">{r.prefix}</span>}
      {animate ? (
        <NumberTicker value={r.value} decimalPlaces={r.digits} {...SPRING} aria-label={text} className="tracking-normal text-ink dark:text-ink" />
      ) : (
        <span className="tabular-nums">{text}</span>
      )}
      {unit}
    </span>
  )
}

const shortDate = (iso: string) => iso.slice(5).replace("-", ".")

function Cell({ item, today, animate }: { item: Item; today: Date; animate: boolean }) {
  const stale = item.date !== null && isStale(item.date, today, item.staleDays)
  return (
    <div role="group" aria-label={item.label} title={item.hint} className="min-w-0 px-2 py-1.5 sm:px-3">
      <div className="text-[0.7rem] text-dim">{item.label}</div>
      <div className="flex flex-wrap items-baseline gap-x-2 font-mono text-sm text-ink">
        {item.readings === null ? <span>—</span> : item.readings.map((r) => <Value key={r.unit} r={r} animate={animate} />)}
      </div>
      <div className="flex flex-wrap items-center gap-1 text-[0.65rem] text-dim">
        {item.date !== null && <time dateTime={item.date}>{shortDate(item.date)}</time>}
        {item.note && <span>{item.note}</span>}
        {stale && <span className="rounded bg-amber/15 px-1 text-amber">오래됨</span>}
      </div>
    </div>
  )
}

function items(m: Market): Item[] {
  const { jet, brent, crack, usdkrw, jet_krw_liter: krw } = m.latest
  return [
    {
      label: "항공유",
      staleDays: STALE_DAYS.eia,
      hint: "미국 걸프연안 항공유 현물(EIA)",
      date: jet?.date ?? null,
      readings: jet
        ? [
            { value: jet.cents_gal, digits: 1, unit: "¢/gal" },
            { value: jet.usd_bbl, digits: 2, unit: "/bbl", prefix: "$" },
          ]
        : null,
    },
    {
      label: "Brent",
      staleDays: STALE_DAYS.eia,
      hint: "Brent 현물(EIA)",
      date: brent?.date ?? null,
      readings: brent ? [{ value: brent.usd_bbl, digits: 2, unit: "/bbl", prefix: "$" }] : null,
    },
    {
      label: "항공유−Brent",
      staleDays: STALE_DAYS.eia,
      hint: "같은 날 항공유($/bbl) − Brent($/bbl), 이 사이트의 계산",
      date: crack?.date ?? null,
      readings: crack ? [{ value: crack.usd_bbl, digits: 2, unit: "/bbl", prefix: "$", signed: true }] : null,
    },
    {
      label: "원/달러",
      staleDays: STALE_DAYS.h10,
      hint: "연준 H.10 정오 매입률(뉴욕)",
      date: usdkrw?.date ?? null,
      readings: usdkrw ? [{ value: usdkrw.krw, digits: 2, unit: "원" }] : null,
    },
    {
      label: "항공유 원화",
      staleDays: STALE_DAYS.eia,
      hint: "항공유 $/gal × 원/달러 ÷ 3.785 L/gal. 환율은 항공유 관측일까지의 마지막 값",
      date: krw?.date ?? null,
      readings: krw ? [{ value: krw.krw_per_liter, digits: 1, unit: "원/L" }] : null,
      note: krw && krw.fx_date !== krw.date ? `환율 ${shortDate(krw.fx_date)}` : undefined,
    },
  ]
}

export function StatusBar({ market, today, loading = false }: { market: Market | null; today: Date; loading?: boolean }) {
  let body: ReactNode
  if (loading) body = <p className="px-3 py-2 text-xs text-dim">시세 불러오는 중…</p>
  else if (market === null) body = <p className="px-3 py-2 text-xs text-amber">시세 데이터를 불러오지 못했습니다</p>
  else {
    const animate = canAnimate()
    body = (
      <div className="mx-auto grid max-w-6xl grid-cols-3 gap-y-1 sm:grid-cols-5">
        {items(market).map((it) => (
          <Cell key={it.label} item={it} today={today} animate={animate} />
        ))}
      </div>
    )
  }
  return (
    // 휴대폰에서는 두 줄이라 높아서 고정하지 않고, sm(640px) 이상에서만 상단 고정
    <header className="z-20 border-b border-line bg-deck/90 backdrop-blur sm:sticky sm:top-0" aria-label="시세 상태 바">
      {body}
    </header>
  )
}
