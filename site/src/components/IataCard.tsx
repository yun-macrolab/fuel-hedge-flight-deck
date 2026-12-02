import { IATA_MONITOR_URL } from "@/lib/copy"

export function IataCard() {
  return (
    <section className="mx-auto max-w-6xl px-4 py-6">
      <a
        href={IATA_MONITOR_URL}
        target="_blank"
        rel="noopener noreferrer"
        className="block rounded-lg border border-line bg-panel px-4 py-4 transition-colors hover:border-mint focus-visible:outline-2 focus-visible:outline-mint"
      >
        <span className="text-sm font-medium text-ink">지역별 항공유 주간 가격 — IATA Jet Fuel Price Monitor</span>
        <span className="mt-1 block text-xs text-dim">IATA 사이트가 새 탭에서 열립니다 ↗</span>
      </a>
    </section>
  )
}
