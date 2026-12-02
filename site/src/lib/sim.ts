// 시뮬레이터 판(site/public/data/sim/v1)의 모양과 읽기 함수. 판은 고정이라 브라우저 기본 캐시를 쓴다.

export type Structure = "A" | "B" | "none"
export interface AxesA { q_mult: number; alpha: number; r1: number }
export interface AxesB { q_mult: number; put: [number, number]; r1: number }
export interface ScenarioSel { vol: number; jump: number; premium: number }

export interface SimStrategyMeta {
  id: string
  structure: Structure
  q_mult: number | null
  alpha: number | null
  put: [number, number] | null
  r1: number | null
  zero_cost: boolean
}

export interface SimManifest {
  schema: 1
  version: string
  built: string
  n_paths: number
  seed: number
  axes: {
    A: { q_mult: number[]; alpha: number[]; r1: number[] }
    B: { q_mult: number[]; put: [number, number][]; r1: number[] }
    scenario: { vol: number[]; jump: number[]; premium: number[] }
  }
  defaults: { A: AxesA; B: AxesB; scenario: ScenarioSel; threshold: number }
  thresholds: number[]
  strategies: SimStrategyMeta[]
  scenarios: (ScenarioSel & { id: string; file: string })[]
  inputs: Record<string, unknown>
  conditions: string[]
}

export interface SimResult {
  mean: number
  p5: number
  p50: number
  p95: number
  p99: number
  peak_p95: number
  exceed: Record<string, number>
  premium: number
  receipt_mean: number
  put_pay_mean: number
  receipt_max: number
  put_pay_max: number
  alpha: number
  zero_cost: boolean
  hist: number[]
}

export interface SimScenario {
  schema: 1
  version: string
  scenario: ScenarioSel & { id: string }
  edges: number[]
  results: Record<string, SimResult>
}

const SIM_DIR = "data/sim/v1/"
const isObj = (x: unknown): x is Record<string, unknown> => typeof x === "object" && x !== null && !Array.isArray(x)

export function strategyId(structure: Structure, a: AxesA, b: AxesB): string {
  if (structure === "A") return `A-q${a.q_mult.toFixed(1)}-a${a.alpha.toFixed(2)}-r${a.r1.toFixed(1)}`
  if (structure === "B") {
    const k1 = Math.round(b.put[0] / 10000)
    const k2 = Math.round(b.put[1] / 10000)
    return `B-q${b.q_mult.toFixed(1)}-p${k1}-${k2}-r${b.r1.toFixed(1)}`
  }
  return "none"
}

export function scenarioId(s: ScenarioSel): string {
  return `v${s.vol}-j${s.jump}-p${s.premium}`
}

export function parseSimManifest(raw: unknown): SimManifest | null {
  if (!isObj(raw) || raw.schema !== 1) return null
  const ax = raw.axes
  if (!isObj(ax) || !isObj(ax.A) || !isObj(ax.B) || !isObj(ax.scenario)) return null
  if (!isObj(raw.defaults) || !Array.isArray(raw.strategies) || !Array.isArray(raw.scenarios)) return null
  if (!Array.isArray(raw.conditions) || !Array.isArray(raw.thresholds)) return null
  return raw as unknown as SimManifest
}

export function parseSimScenario(raw: unknown): SimScenario | null {
  if (!isObj(raw) || raw.schema !== 1 || !Array.isArray(raw.edges) || !isObj(raw.results)) return null
  const bins = raw.edges.length - 1
  for (const r of Object.values(raw.results)) {
    if (!isObj(r) || !Array.isArray(r.hist) || r.hist.length !== bins) return null
  }
  return raw as unknown as SimScenario
}

async function getJson(url: string): Promise<unknown | null> {
  try {
    const res = await fetch(url)
    if (!res.ok) return null
    return await res.json()
  } catch {
    return null
  }
}

export async function loadSimManifest(base: string = import.meta.env.BASE_URL): Promise<SimManifest | null> {
  return parseSimManifest(await getJson(`${base}${SIM_DIR}manifest.json`))
}

export async function loadSimScenario(file: string, base: string = import.meta.env.BASE_URL): Promise<SimScenario | null> {
  return parseSimScenario(await getJson(`${base}${SIM_DIR}${file}`))
}
