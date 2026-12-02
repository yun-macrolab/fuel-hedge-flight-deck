import { render, screen, within } from "@testing-library/react"
import { expect, test } from "vitest"
import type { Market } from "@/lib/market"
import { SAMPLE } from "@/test/sample"
import { StatusBar } from "./StatusBar"

const market = SAMPLE as unknown as Market
const DEC_2 = new Date("2026-12-02T12:00:00+09:00")
const NOV_25 = new Date("2026-11-25T12:00:00+09:00")

const cell = (name: string) => screen.getByRole("group", { name })

test("items appear in the spec order", () => {
  render(<StatusBar market={market} today={NOV_25} />)
  const names = screen.getAllByRole("group").map((g) => g.getAttribute("aria-label"))
  expect(names).toEqual(["항공유", "Brent", "항공유−Brent", "원/달러", "항공유 원화"])
})

test("a null value shows an em dash", () => {
  const m = { ...market, latest: { ...market.latest, crack: null } } as Market
  render(<StatusBar market={m} today={NOV_25} />)
  expect(within(cell("항공유−Brent")).getByText("—")).toBeInTheDocument()
})

// 둘 다 주 1회 공표라 정상 지연이 있다: EIA는 10일, H.10은 14일 넘게 지나야 "오래됨"
test("a normal weekly lag is not stale (jet 11-24 and KRW 11-23 on 12-02)", () => {
  render(<StatusBar market={market} today={DEC_2} />)
  expect(screen.queryByText("오래됨")).toBeNull()
})

test("EIA values older than 10 days are stale", () => {
  render(<StatusBar market={market} today={new Date("2026-12-05T12:00:00+09:00")} />)
  expect(within(cell("항공유")).getByText("오래됨")).toBeInTheDocument()
  expect(within(cell("원/달러")).queryByText("오래됨")).toBeNull()
})

test("H.10 values older than 14 days are stale", () => {
  render(<StatusBar market={market} today={new Date("2026-12-08T12:00:00+09:00")} />)
  expect(within(cell("원/달러")).getByText("오래됨")).toBeInTheDocument()
})

test("fresh values carry no stale badge", () => {
  render(<StatusBar market={market} today={NOV_25} />)
  expect(screen.queryByText("오래됨")).toBeNull()
})

test("values and observation dates are shown", () => {
  render(<StatusBar market={market} today={NOV_25} />)
  const jet = cell("항공유")
  expect(within(jet).getByText("339.7")).toBeInTheDocument()
  expect(within(jet).getByText("142.67")).toBeInTheDocument()
  expect(within(jet).getByText("11.24")).toBeInTheDocument()
  expect(within(cell("원/달러")).getByText("1,343.12")).toBeInTheDocument()
  expect(within(cell("항공유 원화")).getByText("1,205.3")).toBeInTheDocument()
})

test("the spread puts its sign before the dollar sign", () => {
  render(<StatusBar market={market} today={NOV_25} />)
  expect(within(cell("항공유−Brent")).getByText("+$50.87")).toBeInTheDocument()
  const neg = { ...market, latest: { ...market.latest, crack: { date: "2026-11-24", usd_bbl: -3.2 } } } as Market
  render(<StatusBar market={neg} today={NOV_25} />)
  expect(screen.getByText("−$3.20")).toBeInTheDocument()
})

test("missing market shows the load error", () => {
  render(<StatusBar market={null} today={DEC_2} />)
  expect(screen.getByText("시세 데이터를 불러오지 못했습니다")).toBeInTheDocument()
})
