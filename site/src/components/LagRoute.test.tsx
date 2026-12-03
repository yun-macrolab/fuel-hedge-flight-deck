import { render, screen } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"
import { LagRoute } from "./LagRoute"

afterEach(() => vi.unstubAllGlobals())

// 지어낸 시세·단계: 2월 평균 100, 3월 평균 150(+50%)
const days = (m: string, v: number) => Array.from({ length: 12 }, (_, i) => [`${m}-${String(i + 2).padStart(2, "0")}`, v])
const MARKET = {
  schema: 1, generated_at: "x",
  latest: { jet: null, brent: null, wti: null, crack: null, usdkrw: null, jet_krw_liter: null },
  series: { jet_usd_bbl: [...days("2026-01", 95), ...days("2026-02", 100), ...days("2026-03", 150), ...days("2026-04", 140)], brent_usd_bbl: [] },
  sources: [],
}
const st = (month: string, stage: number) => ({ month, stage, zone_usd: [1, 1, 1, 1, 1, 1], dom_krw_net: 0, notice: "https://www.jejuair.net/", notice_dom: "" })
const SURCHARGE = {
  schema: 1, latest: "2026-05", sources: [],
  rule: { start_cents: 150, step_cents: 10, max_stage: 33, cap_usd_bbl: 197.4, window: "전전월 16일~전월 15일" },
  months: [st("2026-02", 5), st("2026-03", 6), st("2026-04", 18), st("2026-05", 33)],
}

function stub({ surcharge = true, market = true } = {}) {
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const body = url.endsWith("surcharge.json") ? (surcharge ? SURCHARGE : null) : url.endsWith("market.json") ? (market ? MARKET : null) : null
    return body ? { ok: true, json: async () => body } : { ok: false, status: 404, json: async () => ({}) }
  }))
}

test("three route nodes are shown", async () => {
  stub()
  render(<LagRoute />)
  expect(screen.getByText("가격 관측 창")).toBeInTheDocument()
  expect(screen.getByText("발권월 단계")).toBeInTheDocument()
  expect(screen.getByText("탑승월")).toBeInTheDocument()
  expect(screen.getByText("전전월 16일~전월 15일 MOPS 평균")).toBeInTheDocument()
})

test("the 2026 example is computed from the data", async () => {
  stub()
  render(<LagRoute />)
  const p = await screen.findByTestId("lag-example")
  expect(p).toHaveTextContent("2026-03")
  expect(p).toHaveTextContent("+50%")
  expect(p).toHaveTextContent("6단계")
  expect(p).toHaveTextContent("18단계")
  expect(p).toHaveTextContent("2026-05 33단계")
})

test("without one of the files there is no example sentence", async () => {
  stub({ surcharge: false })
  render(<LagRoute />)
  expect(await screen.findByText(/급등 직후 몇 달/)).toBeInTheDocument()
  expect(screen.queryByTestId("lag-example")).toBeNull()
})

test("the fall case says the surcharge stays at a higher stage, not above fuel cost", () => {
  stub()
  render(<LagRoute />)
  expect(screen.getByText(/높은 단계에 한동안 머문다/)).toBeInTheDocument()
  expect(screen.queryByText(/할증료가 연료비보다 높다/)).toBeNull()
})
