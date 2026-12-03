import { useEffect, useRef } from "react"
import { BaselineSeries, ColorType, LineSeries, createChart } from "lightweight-charts"
import type { Market, Point } from "@/lib/market"

// 상승 에메랄드(--color-up)·하락 코랄(--color-down): 표시 구간 첫 값보다 위·아래
const COLORS = { up: "#34d399", down: "#fb7185", brent: "#fbbf24", text: "#94a3b8", line: "#1f2937" }
const toData = (pts: Point[] | undefined) => (Array.isArray(pts) ? pts.map(([time, value]) => ({ time, value })) : [])

export function PriceChart({ market }: { market: Market }) {
  const ref = useRef<HTMLDivElement>(null)
  const first = market.series.jet_usd_bbl[0]

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const chart = createChart(el, {
      autoSize: true,
      layout: {
        attributionLogo: true,
        background: { type: ColorType.Solid, color: "transparent" },
        textColor: COLORS.text,
        fontFamily: "ui-monospace, Consolas, monospace",
      },
      grid: { vertLines: { color: COLORS.line }, horzLines: { color: COLORS.line } },
      rightPriceScale: { borderColor: COLORS.line },
      timeScale: { borderColor: COLORS.line },
      localization: { locale: "ko-KR" },
    })
    const data = toData(market.series.jet_usd_bbl)
    const jet = chart.addSeries(BaselineSeries, {
      baseValue: { type: "price", price: data.length ? data[0].value : 0 },
      topLineColor: COLORS.up,
      topFillColor1: "rgba(52, 211, 153, 0.30)",
      topFillColor2: "rgba(52, 211, 153, 0.02)",
      bottomLineColor: COLORS.down,
      bottomFillColor1: "rgba(251, 113, 133, 0.02)",
      bottomFillColor2: "rgba(251, 113, 133, 0.30)",
      lineWidth: 2,
    })
    jet.setData(data)
    const brent = chart.addSeries(LineSeries, { color: COLORS.brent, lineWidth: 1 })
    brent.setData(toData(market.series.brent_usd_bbl))
    chart.timeScale().fitContent()
    return () => chart.remove()
  }, [market])

  return (
    <section className="mx-auto max-w-6xl px-4 pt-10" aria-labelledby="chart-title">
      <h2 id="chart-title" className="text-lg font-semibold">
        항공유와 Brent ($/bbl)
      </h2>
      <p className="mt-1 flex flex-wrap gap-x-4 text-xs text-dim">
        <span>
          <span className="mr-1 inline-block h-2 w-3 rounded-sm bg-up align-middle" />
          <span className="mr-1 inline-block h-2 w-3 rounded-sm bg-down align-middle" />
          미국 걸프연안 항공유 현물{first ? ` — 기준(${first[0]} 첫 값 $${first[1].toFixed(0)}) 위 에메랄드·아래 코랄` : ""}
        </span>
        <span>
          <span className="mr-1 inline-block h-0.5 w-3 bg-amber align-middle" />
          Brent 현물
        </span>
        <span>일간 · 출처 EIA</span>
      </p>
      <div ref={ref} className="mt-3 h-72 w-full sm:h-96" />
    </section>
  )
}
