import { useEffect, useRef } from "react"
import { AreaSeries, ColorType, LineSeries, createChart } from "lightweight-charts"
import type { Market, Point } from "@/lib/market"

const COLORS = { jet: "#5eead4", brent: "#fbbf24", text: "#94a3b8", line: "#1f2937" }
const toData = (pts: Point[] | undefined) => (Array.isArray(pts) ? pts.map(([time, value]) => ({ time, value })) : [])

export function PriceChart({ market }: { market: Market }) {
  const ref = useRef<HTMLDivElement>(null)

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
    const jet = chart.addSeries(AreaSeries, {
      lineColor: COLORS.jet,
      topColor: "rgba(94, 234, 212, 0.28)",
      bottomColor: "rgba(94, 234, 212, 0)",
      lineWidth: 2,
    })
    jet.setData(toData(market.series.jet_usd_bbl))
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
          <span className="mr-1 inline-block h-2 w-3 rounded-sm bg-mint align-middle" />
          미국 걸프연안 항공유 현물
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
