import { fmtEok } from "./fmt"

const W = 400
const H = 120
const PAD = 18 // 아래 눈금 자리

// 헤지 없음(회색)과 선택 구조(민트)를 겹친 분포. 양 끝 칸은 범위 밖 경로까지 합친 열린 칸
export function SimHistogram({ edges, base, sel, threshold, label }: {
  edges: number[]
  base: number[]
  sel: number[] | null
  threshold: number
  label: string
}) {
  const lo = edges[0]
  const hi = edges[edges.length - 1]
  const bins = base.length
  const max = Math.max(1, ...base, ...(sel ?? []))
  const bw = W / bins
  const x = (v: number) => ((v - lo) / (hi - lo)) * W
  const bar = (counts: number[], cls: string) =>
    counts.map((c, i) => {
      const h = (c / max) * (H - 4)
      return <rect key={i} x={i * bw + 0.5} y={H - h} width={Math.max(0, bw - 1)} height={h} className={cls} />
    })
  return (
    <figure className="space-y-1">
      <svg viewBox={`0 0 ${W} ${H + PAD}`} role="img" aria-label={label} className="h-auto w-full">
        {bar(base, "fill-dim/35")}
        {sel && bar(sel, "fill-mint/70")}
        {threshold > lo && threshold < hi && (
          <line x1={x(threshold)} x2={x(threshold)} y1={0} y2={H} className="stroke-amber" strokeWidth={1.5} strokeDasharray="3 2" />
        )}
        <line x1={0} x2={W} y1={H} y2={H} className="stroke-line" />
        <text x={0} y={H + 15} className="fill-dim text-[12px]">{`≤ ${fmtEok(lo)}`}</text>
        {lo < 0 && hi > 0 && x(0) > 80 && x(0) < W - 80 && (
          <text x={x(0)} y={H + 15} textAnchor="middle" className="fill-dim text-[12px]">0</text>
        )}
        <text x={W} y={H + 15} textAnchor="end" className="fill-dim text-[12px]">{`≥ ${fmtEok(hi)}`}</text>
      </svg>
      <figcaption className="flex flex-wrap gap-x-3 text-[0.7rem] text-dim">
        <span><span className="mr-1 inline-block h-2 w-3 rounded-sm bg-dim/50 align-middle" />헤지 없음</span>
        {sel && <span><span className="mr-1 inline-block h-2 w-3 rounded-sm bg-mint/70 align-middle" />선택 구조</span>}
        <span><span className="mr-1 inline-block h-0.5 w-3 bg-amber align-middle" />임계치</span>
        <span>가로: 예산 대비 초과(억원), 세로: 경로 수</span>
      </figcaption>
    </figure>
  )
}
