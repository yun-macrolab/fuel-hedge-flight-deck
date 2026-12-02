import { afterEach, expect, test, vi } from "vitest"
import { SIM_MANIFEST, SIM_P0 } from "@/test/simSample"
import { loadSimManifest, loadSimScenario, parseSimManifest, parseSimScenario, scenarioId, strategyId } from "./sim"

afterEach(() => vi.unstubAllGlobals())

const A = { q_mult: 1.0, alpha: 1.2, r1: 1.0 }
const B = { q_mult: 1.5, put: [130000, 110000] as [number, number], r1: 0.5 }

test("strategy ids match the python format", () => {
  expect(strategyId("A", A, B)).toBe("A-q1.0-a1.20-r1.0")
  expect(strategyId("B", A, B)).toBe("B-q1.5-p13-11-r0.5")
  expect(strategyId("none", A, B)).toBe("none")
})

test("scenario id", () => {
  expect(scenarioId({ vol: 53, jump: 0, premium: 20 })).toBe("v53-j0-p20")
})

test("parseSimManifest accepts v1 and rejects malformed", () => {
  expect(parseSimManifest(SIM_MANIFEST)?.defaults.threshold).toBe(1000)
  expect(parseSimManifest({ ...SIM_MANIFEST, schema: 2 })).toBeNull()
  expect(parseSimManifest({ ...SIM_MANIFEST, axes: undefined })).toBeNull()
  expect(parseSimManifest(null)).toBeNull()
})

test("parseSimScenario checks edges against hist length", () => {
  expect(parseSimScenario(SIM_P0)?.results.none.p95).toBe(1700)
  expect(parseSimScenario({ ...SIM_P0, edges: SIM_P0.edges.slice(1) })).toBeNull()
})

test("loaders fetch the v1 paths and return null on failure", async () => {
  const ok = vi.fn().mockResolvedValue({ ok: true, json: async () => SIM_MANIFEST })
  vi.stubGlobal("fetch", ok)
  expect((await loadSimManifest("/b/"))?.version).toBe("v1.0")
  expect(ok).toHaveBeenCalledWith("/b/data/sim/v1/manifest.json")
  const nf = vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) })
  vi.stubGlobal("fetch", nf)
  expect(await loadSimScenario("v53-j0-p0.json", "/b/")).toBeNull()
  expect(nf).toHaveBeenCalledWith("/b/data/sim/v1/v53-j0-p0.json")
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")))
  expect(await loadSimManifest("/b/")).toBeNull()
})
