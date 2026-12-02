import { render, screen, within } from "@testing-library/react"
import { expect, test } from "vitest"
import { DepartureBoard, type BoardColumn, type BoardRow } from "./DepartureBoard"

const COLUMNS: BoardColumn[] = [
  { key: "month", label: "발권월", chars: 7 },
  { key: "stage", label: "단계", chars: 2, align: "right" },
  { key: "z6", label: "6구간", chars: 4, align: "right", phone: "hide" },
  { key: "range", label: "금액", chars: 8, phone: "only" },
  { key: "note", label: "비고", chars: 5 },
]
const ROWS: BoardRow[] = [
  { id: "2026-04", status: "up", cells: { month: "2026-04", stage: "18", z6: "$68", range: "$29~68", note: "▲+12" } },
  { id: "2026-05", status: "cap", cells: { month: "2026-05", stage: "33", z6: "$126", range: "$52~126", note: "CAP" } },
  { id: "2026-12", status: "now", cells: { month: "2026-12", stage: "25", z6: "$95", range: "$40~95", note: "NOW" } },
]

test("renders a table with column headers and one row per item", () => {
  render(<DepartureBoard title="DEPARTURES · 테스트" columns={COLUMNS} rows={ROWS} />)
  const table = screen.getByRole("table", { name: "DEPARTURES · 테스트" })
  expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["발권월", "단계", "6구간", "금액", "비고"])
  expect(within(table).getAllByRole("row")).toHaveLength(1 + ROWS.length)
})

test("row status is exposed for styling", () => {
  render(<DepartureBoard title="t" columns={COLUMNS} rows={ROWS} />)
  expect(screen.getByText("CAP").closest("tr")).toHaveAttribute("data-status", "cap")
  expect(screen.getByText("NOW").closest("tr")).toHaveAttribute("data-status", "now")
})

test("phone-only and phone-hidden columns get responsive classes", () => {
  render(<DepartureBoard title="t" columns={COLUMNS} rows={ROWS} />)
  expect(screen.getByRole("columnheader", { name: "6구간" }).className).toContain("hidden sm:table-cell")
  expect(screen.getByRole("columnheader", { name: "금액" }).className).toContain("sm:hidden")
})

test("without animation the final text is shown at once", () => {
  render(<DepartureBoard title="t" columns={COLUMNS} rows={ROWS} />)
  expect(screen.getByText("$126")).toBeInTheDocument()
  expect(screen.getByText("▲+12")).toBeInTheDocument()
})
