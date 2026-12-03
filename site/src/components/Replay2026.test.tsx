import { render, screen, within } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"
import { Replay2026 } from "./Replay2026"

afterEach(() => vi.unstubAllGlobals())

// 지어낸 숫자
// 할증료 수입은 하한(한국 출발만)~상한(한국 도착 포함) 범위, 갭은 그 반대 범위
const q = (quarter: string, fuel: number, sur: number, a: [number, number, number]) => ({
  quarter, fuel_usd_k: 1, fx_q: 1400, fuel_krw: fuel, surcharge_lo: sur, surcharge_hi: sur * 2, gap_lo: fuel - sur * 2, gap_hi: fuel - sur,
  a_receipt: { "0": a[0], "20": a[1], "40": a[2] },
})
const REPLAY = {
  schema: 1,
  quarters: [q("1Q26", 1000, 300, [10, 20, 30]), q("2Q26", 1500, 400, [100, 100, 100]), q("3Q26", 1600, 900, [50, 60, 70])],
  strikes: { forward_usd_bbl: 80, fx_trade: 1400, K1: 140000, K2: 220000, alpha: 1.2 },
  assumptions: ["가정 기반 재현이지 실제 손익 아님.", "지어낸 조건 둘"],
  sources: [{ label: "출처 하나", url: "https://example.org/a" }],
  monthly_surcharge_krw: {},
}

const ok = () => vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => REPLAY }))

test("quarter board with the disclaimer, estimate badge and ranges", async () => {
  ok()
  render(<Replay2026 />)
  const table = await screen.findByRole("table", { name: /2026 분기 재현/ })
  expect(within(table).getAllByRole("row").filter((r) => r.getAttribute("data-row"))).toHaveLength(3)
  expect(screen.getAllByText(/가정 기반 재현이지 실제 손익 아님/).length).toBeGreaterThan(0)
  expect(screen.getAllByText("추정").length).toBeGreaterThan(0)
  expect(within(table).getByText("10억~30억")).toBeInTheDocument()
  expect(within(table).getByText("100억")).toBeInTheDocument()            // 범위가 한 값이면 하나만
  expect(within(table).getByText("1,500억").closest("tr")).toHaveAttribute("data-status", "up")   // 갭이 전 분기보다 커짐
  expect(within(table).getByText("1,600억").closest("tr")).toHaveAttribute("data-status", "down")
  // 수입·갭은 범위, 비고 칸 ▲▼, A안 열은 (추정), 캡션은 프리미엄 미차감
  expect(within(table).getByText("300억~600억")).toBeInTheDocument()
  expect(within(table).getByText("400억~700억")).toBeInTheDocument()
  expect(within(table).getByText("1,500억").closest("tr")).toHaveTextContent("▲")
  expect(within(table).getByRole("columnheader", { name: "A안이었다면(추정)" })).toBeInTheDocument()
  expect(screen.getByText(/선지급 프리미엄 미차감/)).toBeInTheDocument()
})

test("conditions and sources are listed", async () => {
  ok()
  render(<Replay2026 />)
  expect(await screen.findByText("지어낸 조건 둘")).toBeInTheDocument()
  expect(screen.getByRole("link", { name: /출처 하나/ })).toHaveAttribute("href", "https://example.org/a")
})

test("a 404 keeps the section with an error line", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) }))
  render(<Replay2026 />)
  expect(await screen.findByText("재현 자료를 불러오지 못했습니다")).toBeInTheDocument()
  expect(screen.getByRole("heading", { name: /블랙박스/ })).toBeInTheDocument()
})
