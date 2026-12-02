// 시뮬레이터 테스트 표본 — 전부 지어낸 숫자(판 v1 JSON 모양만 같다)

const N = 100
// 40칸, 합 N
export const hist = (peak: number): number[] => Array.from({ length: 40 }, (_, i) => (i === peak ? N - 39 : 1))
const edges = Array.from({ length: 41 }, (_, i) => -500 + i * 100)

const res = (o: Partial<Record<string, unknown>>) => ({
  mean: 100, p5: -300, p50: 50, p95: 1000, p99: 2000, peak_p95: 1100,
  exceed: { "500": 0.2, "1000": 0.05, "1500": 0.02 },
  premium: 0, receipt_mean: 0, put_pay_mean: 0, receipt_max: 0, put_pay_max: 0, alpha: 0, zero_cost: true, hist: hist(5),
  ...o,
})

export const SIM_MANIFEST = {
  schema: 1, version: "v1.0", built: "2026-12-03", n_paths: N, seed: 1,
  axes: {
    A: { q_mult: [0.5, 1.0, 1.5], alpha: [1.1, 1.2, 1.3], r1: [0.0, 0.5, 1.0] },
    B: { q_mult: [0.5, 1.0, 1.5], put: [[120000, 100000], [130000, 110000], [140000, 120000]], r1: [0.0, 0.5, 1.0] },
    scenario: { vol: [36, 53, 77], jump: [0, 1], premium: [0, 20, 40] },
  },
  defaults: { A: { q_mult: 1.0, alpha: 1.2, r1: 1.0 }, B: { q_mult: 1.0, put: [130000, 110000], r1: 1.0 },
    scenario: { vol: 53, jump: 0, premium: 0 }, threshold: 1000 },
  thresholds: [500, 1000, 1500],
  strategies: [
    { id: "none", structure: "none", q_mult: null, alpha: null, put: null, r1: null, zero_cost: true },
    { id: "A-q1.0-a1.20-r1.0", structure: "A", q_mult: 1.0, alpha: 1.2, put: null, r1: 1.0, zero_cost: true },
    { id: "A-q1.5-a1.20-r1.0", structure: "A", q_mult: 1.5, alpha: 1.2, put: null, r1: 1.0, zero_cost: true },
    { id: "A-q1.0-a1.20-r0.0", structure: "A", q_mult: 1.0, alpha: 1.2, put: null, r1: 0.0, zero_cost: true },
    { id: "A-q1.5-a1.20-r0.0", structure: "A", q_mult: 1.5, alpha: 1.2, put: null, r1: 0.0, zero_cost: true },
    { id: "B-q1.0-p13-11-r0.0", structure: "B", q_mult: 1.0, alpha: 1.26, put: [130000, 110000], r1: 0.0, zero_cost: true },
    { id: "B-q1.0-p12-10-r0.0", structure: "B", q_mult: 1.0, alpha: 1.6, put: [120000, 100000], r1: 0.0, zero_cost: false },
    { id: "B-q1.0-p13-11-r1.0", structure: "B", q_mult: 1.0, alpha: 1.26, put: [130000, 110000], r1: 1.0, zero_cost: true },
    { id: "B-q1.0-p12-10-r1.0", structure: "B", q_mult: 1.0, alpha: 1.6, put: [120000, 100000], r1: 1.0, zero_cost: false },
  ],
  scenarios: [
    { id: "v53-j0-p0", file: "v53-j0-p0.json", vol: 53, jump: 0, premium: 0 },
    { id: "v53-j0-p20", file: "v53-j0-p20.json", vol: 53, jump: 0, premium: 20 },
  ],
  inputs: { fx: 1300, fx_date: "2026-11-23", steo_release: "2026-11" },
  conditions: ["조건 하나(지어낸 문장)", "조건 둘(지어낸 문장)"],
}

export const SIM_P0 = {
  schema: 1, version: "v1.0", scenario: { id: "v53-j0-p0", vol: 53, jump: 0, premium: 0 }, edges,
  results: {
    none: res({ p95: 1700, exceed: { "500": 0.2, "1000": 0.09, "1500": 0.06 }, hist: hist(12) }),
    "A-q1.0-a1.20-r1.0": res({ p95: 620, premium: 275, receipt_mean: 250, receipt_max: 240, alpha: 1.2, exceed: { "500": 0.1, "1000": 0.004, "1500": 0.001 } }),
    "A-q1.5-a1.20-r1.0": res({ p95: 601, premium: 300, receipt_mean: 270, receipt_max: 360, alpha: 1.2 }),
    "B-q1.0-p13-11-r1.0": res({ p95: 630, premium: 231, receipt_mean: 229, put_pay_mean: 26, put_pay_max: 201, alpha: 1.26 }),
    "B-q1.0-p12-10-r1.0": res({ p95: 640, premium: 300, receipt_mean: 230, put_pay_mean: 20, put_pay_max: 201, alpha: 1.6, zero_cost: false }),
    // ① 없는 같은 칸(같은 경로): 콜스프레드 몫과 ① 몫을 나눌 때 쓴다
    "A-q1.0-a1.20-r0.0": res({ p95: 1529, premium: 45, receipt_mean: 44, receipt_max: 240, alpha: 1.2 }),
    "A-q1.5-a1.20-r0.0": res({ p95: 1480, premium: 67, receipt_mean: 66, receipt_max: 360, alpha: 1.2 }),
    "B-q1.0-p13-11-r0.0": res({ p95: 1572, premium: 0, receipt_mean: 23, put_pay_mean: 26, put_pay_max: 201, alpha: 1.26 }),
    "B-q1.0-p12-10-r0.0": res({ p95: 1590, premium: 69, receipt_mean: 20, put_pay_mean: 20, put_pay_max: 201, alpha: 1.6, zero_cost: false }),
  },
}

export const SIM_P20 = {
  ...SIM_P0, scenario: { id: "v53-j0-p20", vol: 53, jump: 0, premium: 20 },
  results: { ...SIM_P0.results, none: res({ p95: 2900, hist: hist(20) }), "A-q1.0-a1.20-r1.0": res({ p95: 580, premium: 275 }) },
}
