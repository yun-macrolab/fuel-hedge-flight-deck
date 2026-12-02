import { fmtNumber } from "@/lib/format"
import type { SimManifest } from "@/lib/sim"

export function SimConditions({ manifest }: { manifest: SimManifest }) {
  return (
    <details className="rounded-lg border border-line bg-panel/80 p-3 text-xs leading-relaxed text-dim">
      <summary className="cursor-pointer text-sm font-medium text-ink">숫자의 조건</summary>
      <ol className="mt-2 list-decimal space-y-1.5 pl-5">
        {manifest.conditions.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ol>
      <p className="mt-2">{`판 ${manifest.version} · 계산 ${manifest.built} · 경로 ${fmtNumber(manifest.n_paths, 0)}개`}</p>
    </details>
  )
}
