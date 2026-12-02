import { afterEach, expect, test, vi } from "vitest"
import { loadMarket, parseMarket } from "./market"
import { SAMPLE } from "@/test/sample"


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
