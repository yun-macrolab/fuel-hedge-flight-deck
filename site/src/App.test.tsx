import { render, screen } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"
import App from "./App"

afterEach(() => vi.unstubAllGlobals())

test("404s on every data file keep the page up", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) }))
  render(<App />)
  expect(await screen.findByText("시세 데이터를 불러오지 못했습니다")).toBeInTheDocument()
  expect(await screen.findByText("시뮬레이터 자료를 불러오지 못했습니다")).toBeInTheDocument()
  expect(screen.getByText("할증료가 막지 못하는 구간, 얼마를 내고 어디까지 막을까?")).toBeInTheDocument()
  expect(screen.getAllByText("교육용 예시 · 투자 권유 아님 · 제주항공과 무관").length).toBeGreaterThan(0)
})
