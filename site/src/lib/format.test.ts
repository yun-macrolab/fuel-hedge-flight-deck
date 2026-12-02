import { describe, expect, test } from "vitest"
import { fmtNumber, fmtSigned, isStale } from "./format"

describe("format", () => {
  test("fmtNumber adds thousands separators", () => expect(fmtNumber(1205.3, 1)).toBe("1,205.3"))
  test("fmtNumber pads decimals", () => expect(fmtNumber(91.8, 2)).toBe("91.80"))
  test("fmtSigned shows sign", () => {
    expect(fmtSigned(1.2, 1)).toBe("+1.2")
    expect(fmtSigned(-0.5, 1)).toBe("−0.5")
    expect(fmtSigned(0, 1)).toBe("0.0")
  })
  test("isStale after 7 days only", () => {
    const today = new Date("2026-12-02T00:00:00+09:00")
    expect(isStale("2026-11-25", today)).toBe(false)
    expect(isStale("2026-11-24", today)).toBe(true)
  })
})
