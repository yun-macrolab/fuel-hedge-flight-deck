import { afterEach, expect, test, vi } from "vitest"
import { loadMarket, parseMarket } from "./market"

export const SAMPLE = {
  schema: 1,
  generated_at: "2026-12-02T08:53:06Z",
  latest: {
    jet: { date: "2026-11-24", usd_gal: 3.397, cents_gal: 339.7, usd_bbl: 142.674 },
    brent: { date: "2026-11-24", usd_bbl: 91.8 },
    wti: { date: "2026-11-24", usd_bbl: 82.24 },
    crack: { date: "2026-11-24", usd_bbl: 50.874 },
    usdkrw: { date: "2026-11-23", krw: 1343.12 },
    jet_krw_liter: { date: "2026-11-24", fx_date: "2026-11-23", krw_per_liter: 1205.3 },
  },
  series: { jet_usd_bbl: [["2026-11-24", 142.674]], brent_usd_bbl: [["2026-11-24", 91.8]] },
  sources: [],
}

afterEach(() => vi.unstubAllGlobals())

test("parseMarket rejects malformed", () => {
  expect(parseMarket(null)).toBeNull()
  expect(parseMarket({ schema: 2 })).toBeNull()
  expect(parseMarket({ schema: 1, latest: {}, series: {} })).toBeNull()
})

test("parseMarket accepts the pipeline shape", () => {
  expect(parseMarket(SAMPLE)?.latest.jet?.cents_gal).toBe(339.7)
})

test("parseMarket keeps null latest entries", () => {
  const m = parseMarket({ ...SAMPLE, latest: { ...SAMPLE.latest, crack: null } })
  expect(m?.latest.crack).toBeNull()
})

test("loadMarket fetches base + data/market.json and returns null on failure", async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => SAMPLE })
  vi.stubGlobal("fetch", fetchMock)
  expect((await loadMarket("/base/"))?.schema).toBe(1)
  expect(fetchMock).toHaveBeenCalledWith("/base/data/market.json", { cache: "no-cache" })
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, json: async () => ({}) }))
  expect(await loadMarket("/base/")).toBeNull()
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")))
  expect(await loadMarket("/base/")).toBeNull()
})
