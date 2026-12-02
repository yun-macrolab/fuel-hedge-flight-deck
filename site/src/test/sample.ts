// 테스트용 market.json 표본(파이프라인 출력 모양)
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
