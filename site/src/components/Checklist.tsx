import { CHECKLIST } from "@/content/checklist"

// 이륙 전 체크리스트: 회계·규제·실행 절차. 체크 표시는 장식(상태 저장 없음)
export function Checklist() {
  return (
    <section className="mx-auto max-w-6xl px-4 pt-12" aria-labelledby="checklist-title">
      <h2 id="checklist-title" className="text-lg font-semibold">이륙 전 체크리스트</h2>
      <p className="mt-1 text-xs text-dim">상품을 실제로 걸기 전에 확인할 것. 공개 근거만 — 항목마다 원문 링크.</p>
      <div className="mt-4 grid gap-4 md:grid-cols-3">
        {CHECKLIST.map((g) => (
          <div key={g.group} className="rounded-lg border border-line bg-panel/80 p-4">
            <h3 className="font-mono text-sm tracking-widest text-mint">{g.group}</h3>
            <ul className="mt-3 space-y-3">
              {g.items.map((it) => (
                <li key={it.text} className="grid grid-cols-[1rem_minmax(0,1fr)] gap-2 text-sm leading-relaxed text-ink">
                  <span aria-hidden className="mt-1 inline-block h-3.5 w-3.5 rounded-sm border border-mint/70 text-center text-[0.6rem] leading-[0.8rem] text-mint">
                    ✓
                  </span>
                  <span>
                    {it.text}{" "}
                    <a href={it.source.url} target="_blank" rel="noopener noreferrer" className="whitespace-nowrap text-xs text-dim underline hover:text-ink">
                      {it.source.label} ↗
                    </a>
                  </span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  )
}
