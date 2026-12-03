// pipeline/replay.py가 만드는 replay_2026.json(2026 분기 재현)

export interface ReplayQuarter {
  quarter: string
  fuel_usd_k: number
  fx_q: number | null
  fuel_krw: number | null
  surcharge_krw: number | null
  gap_krw: number | null
  a_receipt: Record<string, number> | null
}

export interface Replay {
  schema: 1
  quarters: ReplayQuarter[]
  strikes: Record<string, number>
  assumptions: string[]
  sources: { label: string; url: string }[]
}

const isObj = (x: unknown): x is Record<string, unknown> => typeof x === "object" && x !== null && !Array.isArray(x)

export function parseReplay(raw: unknown): Replay | null {
  if (!isObj(raw) || raw.schema !== 1 || !Array.isArray(raw.quarters) || raw.quarters.length === 0) return null
  if (!Array.isArray(raw.assumptions) || !Array.isArray(raw.sources)) return null
  for (const q of raw.quarters) if (!isObj(q) || typeof q.quarter !== "string") return null
  return raw as unknown as Replay
}

export async function loadReplay(base: string = import.meta.env.BASE_URL): Promise<Replay | null> {
  try {
    const res = await fetch(`${base}data/replay_2026.json`, { cache: "no-cache" })
    if (!res.ok) return null
    return parseReplay(await res.json())
  } catch {
    return null
  }
}
