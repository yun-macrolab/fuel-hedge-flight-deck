import { render, screen } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"
import { Altimeter } from "./Altimeter"

afterEach(() => vi.unstubAllGlobals())

// 제주항공 공지 단계(공개 사실)로 만든 표본. 금액은 1·6구간만 의미 있게 둔다
const STAGES: [string, number, number, number][] = [
  ["2025-12", 7, 11, 25], ["2026-01", 7, 11, 25], ["2026-02", 5, 8, 18], ["2026-03", 6, 9, 22], ["2026-04", 18, 29, 68],
  ["2026-05", 33, 52, 126], ["2026-06", 27, 43, 103], ["2026-07", 19, 30, 72], ["2026-08", 14, 22, 52], ["2026-09", 21, 33, 79],
  ["2026-10", 23, 37, 87], ["2026-11", 27, 43, 103], ["2026-12", 25, 40, 95],
]
const SURCHARGE = {
  schema: 1,
  months: STAGES.map(([month, stage, z1, z6]) => ({
    month, stage, zone_usd: [z1, 0, 0, 0, 0, z6], dom_krw_net: 23000,
    notice: `https://www.jejuair.net/ko/customerServiceCenter/noticeDetail.do?billboardNo=${month}`, notice_dom: "https://www.jejuair.net/",
  })),
  latest: "2026-12",
  rule: { start_cents: 150, step_cents: 10, max_stage: 33, cap_usd_bbl: 197.4, window: "전전월 16일~전월 15일" },
  sources: ["s"],
}

const ok = () => vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => SURCHARGE }))

test("this month is shown when its notice exists", async () => {
  ok()
  render(<Altimeter today={new Date("2026-12-03T10:00:00+09:00")} />)
  expect(await screen.findByText(/이번 달 발권분 25단계/)).toBeInTheDocument()
  expect(screen.getByText("NOW").closest("tr")).toHaveAttribute("data-status", "now")
})

test("latest notice is labeled when this month is missing", async () => {
  ok()
  render(<Altimeter today={new Date("2027-01-05T10:00:00+09:00")} />)
  expect(await screen.findByText(/최신 공지 2026-12/)).toBeInTheDocument()
})

test("the board lists 2026 issue months with the cap and the changes", async () => {
  ok()
  render(<Altimeter today={new Date("2026-12-03T10:00:00+09:00")} />)
  await screen.findByText(/이번 달 발권분/)
  const rows = screen.getAllByRole("row").filter((r) => r.getAttribute("data-row"))
  expect(rows).toHaveLength(12)
  expect(screen.getAllByText("CAP")).toHaveLength(1)
  expect(screen.getByText("CAP").closest("tr")).toHaveAttribute("data-row", "2026-05")
  expect(screen.getByText("▲+12").closest("tr")).toHaveAttribute("data-row", "2026-04")
})

test("a 404 keeps the section with an error line", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) }))
  render(<Altimeter />)
  expect(await screen.findByText("할증료 자료를 불러오지 못했습니다")).toBeInTheDocument()
  expect(screen.getByRole("heading", { name: /고도계/ })).toBeInTheDocument()
})
