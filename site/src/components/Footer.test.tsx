import { render, screen } from "@testing-library/react"
import { expect, test } from "vitest"
import { Footer } from "./Footer"

test("credits show the simulator version and the explainer sources", () => {
  render(<Footer market={null} simVersion="v1.0 · 2026-12-03" />)
  expect(screen.getByText(/판 v1\.0 · 2026-12-03/)).toBeInTheDocument()
  for (const s of [/STEO/, /DART/, /항공정보포털/, /유류할증료 공지/]) expect(screen.getAllByText(s).length).toBeGreaterThan(0)
  expect(screen.getByText("교육용 예시 · 투자 권유 아님 · 제주항공과 무관")).toBeInTheDocument()
})

test("no version line without a simulator manifest", () => {
  render(<Footer market={null} />)
  expect(screen.queryByText(/시뮬레이터 판/)).toBeNull()
})
