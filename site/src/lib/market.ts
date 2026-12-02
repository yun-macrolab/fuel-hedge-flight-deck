// pipeline/market.py가 만드는 market.json의 모양과 읽기 함수

export type Point = [string, number]

export interface Market {
  schema: 1
  generated_at: string
  latest: {
    jet: { date: string; usd_gal: number; cents_gal: number; usd_bbl: number } | null
    brent: { date: string; usd_bbl: number } | null
    wti: { date: string; usd_bbl: number } | null
    crack: { date: string; usd_bbl: number } | null
    usdkrw: { date: string; krw: number } | null
    jet_krw_liter: { date: string; fx_date: string; krw_per_liter: number } | null
  }
  series: { jet_usd_bbl: Point[]; brent_usd_bbl: Point[] }
  sources: { name: string; ids: string[]; retrieved: string }[]
}

const isObj = (x: unknown): x is Record<string, unknown> => typeof x === "object" && x !== null && !Array.isArray(x)

export function parseMarket(raw: unknown): Market | null {
  if (!isObj(raw) || raw.schema !== 1) return null
  if (!isObj(raw.latest) || !isObj(raw.series) || !Array.isArray(raw.series.jet_usd_bbl)) return null
  return raw as unknown as Market
}

export async function loadMarket(base: string = import.meta.env.BASE_URL): Promise<Market | null> {
  try {
    const res = await fetch(`${base}data/market.json`, { cache: "no-cache" })
    if (!res.ok) return null
    return parseMarket(await res.json())
  } catch {
    return null
  }
}
