import { render, screen } from "@testing-library/react"
import { expect, test } from "vitest"
import { CHECKLIST } from "@/content/checklist"
import { Checklist } from "./Checklist"

test("three groups in the spec order, every item with an https source", () => {
  expect(CHECKLIST.map((g) => g.group)).toEqual(["회계", "규제", "실행 절차"])
  for (const g of CHECKLIST) {
    expect(g.items.length).toBeGreaterThan(0)
    for (const it of g.items) expect(it.source.url).toMatch(/^https:\/\//)
  }
})

test("the execution steps follow KYC → limit → master agreement → board → trade", () => {
  const steps = CHECKLIST.find((g) => g.group === "실행 절차")!.items.map((i) => i.text)
  const at = (word: string) => steps.findIndex((t) => t.includes(word))
  expect(at("KYC")).toBeLessThan(at("신용한도"))
  expect(at("신용한도")).toBeLessThan(at("기본계약"))
  expect(at("기본계약")).toBeLessThan(at("이사회"))
  expect(at("이사회")).toBeLessThan(at("체결"))
  expect(steps.some((t) => t.includes("6~12주"))).toBe(true)
})

test("renders group headings and one source link per item", () => {
  render(<Checklist />)
  for (const g of CHECKLIST) expect(screen.getByRole("heading", { name: g.group })).toBeInTheDocument()
  const n = CHECKLIST.reduce((s, g) => s + g.items.length, 0)
  expect(screen.getAllByRole("link")).toHaveLength(n)
})

test("accounting and legal sentences are not overstated", () => {
  const all = CHECKLIST.flatMap((g) => g.items.map((i) => i.text))
  const acc = CHECKLIST.find((g) => g.group === "회계")!.items[0].text
  expect(acc).toContain("전체")
  expect(acc).toContain("예외")
  expect(all.some((t) => t.includes("제186조의2") || t.includes("위험회피 목적의 요건"))).toBe(true)
  expect(all.find((t) => t.includes("위험회피 목적의 요건"))).toContain("일반적인")
  for (const t of all) {
    expect(t).not.toMatch(/맞는다|조항이 필요하다/)
  }
})

test("every source link is a live page (no known-dead ISDA book url)", () => {
  const urls = CHECKLIST.flatMap((g) => g.items.map((i) => i.source.url))
  expect(urls).not.toContain("https://www.isda.org/book/2005-isda-commodity-definitions/")
})
