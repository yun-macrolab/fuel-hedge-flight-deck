// pipeline/update.py가 IATA 스위치를 켰을 때만 만드는 iata.json(꺼져 있으면 파일이 없어 404)

export interface Iata {
  schema: 1
  retrieved: string
  global_usd_bbl: number
  wow_pct: number
  source: string
}

const isNum = (x: unknown): x is number => typeof x === "number" && Number.isFinite(x)

export function parseIata(raw: unknown): Iata | null {
  if (typeof raw !== "object" || raw === null) return null
  const r = raw as Record<string, unknown>
  if (r.schema !== 1 || !isNum(r.global_usd_bbl) || !isNum(r.wow_pct)) return null
  if (typeof r.retrieved !== "string" || typeof r.source !== "string") return null
  return r as unknown as Iata
}

export async function loadIata(base: string = import.meta.env.BASE_URL): Promise<Iata | null> {
  try {
    const res = await fetch(`${base}data/iata.json`, { cache: "no-cache" })
    if (!res.ok) return null
    return parseIata(await res.json())
  } catch {
    return null
  }
}
