import { render, screen } from "@testing-library/react"
import { expect, test } from "vitest"
import { IataCard } from "./IataCard"

const FAKE = { schema: 1 as const, retrieved: "2026-01-07", global_usd_bbl: 123.45, wow_pct: -2.5, source: "© S&P Global (Platts), via IATA Jet Fuel Price Monitor" }

test("switched off: only the link card", () => {
  render(<IataCard iata={null} />)
  expect(screen.getByRole("link", { name: /IATA Jet Fuel Price Monitor/ })).toHaveAttribute("target", "_blank")
  expect(screen.queryByText(/전 세계 평균/)).toBeNull()
})

test("switched on: weekly global average with change, date and source", () => {
  render(<IataCard iata={FAKE} />)
  expect(screen.getByText(/전 세계 평균/)).toBeInTheDocument()
  expect(screen.getByText("$123.45")).toBeInTheDocument()
  expect(screen.getByText("−2.5%")).toBeInTheDocument()
  expect(screen.getByText(/2026-01-07/)).toBeInTheDocument()
  expect(screen.getByText(/S&P Global \(Platts\)/)).toBeInTheDocument()
})
