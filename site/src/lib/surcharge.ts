// pipeline/surcharge.py가 만드는 surcharge.json(제주항공 유류할증료 공지 → 발권월 단계)

export interface SurchargeMonth {
  month: string
  stage: number
  zone_usd: number[]
  dom_krw_net: number
  notice: string
  notice_dom: string
}

export interface Surcharge {
  schema: 1
  months: SurchargeMonth[]
  latest: string
  rule: { start_cents: number; step_cents: number; max_stage: number; cap_usd_bbl: number; window: string }
  sources: string[]
}

const isObj = (x: unknown): x is Record<string, unknown> => typeof x === "object" && x !== null && !Array.isArray(x)

export function parseSurcharge(raw: unknown): Surcharge | null {
  if (!isObj(raw) || raw.schema !== 1 || typeof raw.latest !== "string" || !isObj(raw.rule)) return null
  if (!Array.isArray(raw.months) || raw.months.length === 0) return null
  for (const m of raw.months) {
    if (!isObj(m) || typeof m.month !== "string" || typeof m.stage !== "number" || !Array.isArray(m.zone_usd)) return null
  }
  return raw as unknown as Surcharge
}

export async function loadSurcharge(base: string = import.meta.env.BASE_URL): Promise<Surcharge | null> {
  try {
    const res = await fetch(`${base}data/surcharge.json`, { cache: "no-cache" })
    if (!res.ok) return null
    return parseSurcharge(await res.json())
  } catch {
    return null
  }
}

// 오늘의 한국 시간 연-월(YYYY-MM)
export function kstMonth(d: Date): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Seoul", year: "numeric", month: "2-digit" }).format(d).slice(0, 7)
}
