import { afterEach, expect, test, vi } from "vitest"
import { loadIata, parseIata } from "./iata"

// 지어낸 숫자만(스펙: IATA 테스트 자료는 가짜 값)
export const FAKE_IATA = {
  schema: 1,
  retrieved: "2026-01-07",
  global_usd_bbl: 123.45,
  wow_pct: -2.5,
  source: "© S&P Global (Platts), via IATA Jet Fuel Price Monitor",
}

afterEach(() => vi.unstubAllGlobals())

test("parseIata accepts the pipeline shape and rejects anything else", () => {
  expect(parseIata(FAKE_IATA)?.global_usd_bbl).toBe(123.45)
  expect(parseIata(null)).toBeNull()
  expect(parseIata({ ...FAKE_IATA, schema: 2 })).toBeNull()
  expect(parseIata({ ...FAKE_IATA, global_usd_bbl: "1" })).toBeNull()
})

test("loadIata returns null on 404 (IATA switched off)", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) }))
  expect(await loadIata("/b/")).toBeNull()
})

test("loadIata fetches base + data/iata.json", async () => {
  const f = vi.fn().mockResolvedValue({ ok: true, json: async () => FAKE_IATA })
  vi.stubGlobal("fetch", f)
  expect((await loadIata("/b/"))?.wow_pct).toBe(-2.5)
  expect(f).toHaveBeenCalledWith("/b/data/iata.json", { cache: "no-cache" })
})
