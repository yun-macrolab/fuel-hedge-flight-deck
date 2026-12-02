import { GridPattern } from "@/components/magicui/grid-pattern"
import { DISCLAIMER } from "@/lib/copy"

export function SimulatorSlot() {
  return (
    <section className="relative overflow-hidden border-b border-line px-4 py-16 sm:py-24" aria-labelledby="sim-title">
      <GridPattern
        width={32}
        height={32}
        className="fill-line/40 stroke-line [mask-image:radial-gradient(ellipse_at_center,white,transparent_75%)]"
      />
      <div className="relative mx-auto max-w-3xl text-center">
        <p className="font-mono text-xs tracking-widest text-mint">FUEL HEDGE FLIGHT DECK</p>
        <h1 id="sim-title" className="mt-3 text-2xl font-semibold leading-snug break-keep sm:text-4xl">
          할증료가 막지 못하는 구간, 얼마를 내고 어디까지 막을까?
        </h1>
        <p className="mt-6 inline-block rounded border border-line bg-panel px-3 py-1.5 text-sm text-dim">시뮬레이터 준비 중</p>
        <p className="mt-4 text-xs text-dim">{DISCLAIMER}</p>
      </div>
    </section>
  )
}
