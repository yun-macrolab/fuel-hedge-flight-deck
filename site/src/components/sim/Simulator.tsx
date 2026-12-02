import { useEffect, useMemo, useRef, useState } from "react"
import { GridPattern } from "@/components/magicui/grid-pattern"
import { DISCLAIMER } from "@/lib/copy"
import { canAnimate } from "@/lib/motion"
import {
  loadSimManifest,
  loadSimScenario,
  scenarioId,
  strategyId,
  type AxesA,
  type AxesB,
  type ScenarioSel,
  type SimManifest,
  type SimScenario,
  type Structure,
} from "@/lib/sim"
import { SimConditions } from "./SimConditions"
import { SimControls } from "./SimControls"
import { SimResults, SimSummary } from "./SimResults"

function SimBody({ manifest }: { manifest: SimManifest }) {
  const d = manifest.defaults
  const [structure, setStructure] = useState<Structure>("A")
  // 축은 구조별로 따로 보관: 구조를 바꿨다 돌아와도 그대로
  const [axesA, setAxesA] = useState<AxesA>({ ...d.A })
  const [axesB, setAxesB] = useState<AxesB>({ ...d.B, put: [d.B.put[0], d.B.put[1]] })
  const [scen, setScen] = useState<ScenarioSel>({ ...d.scenario })
  const [threshold, setThreshold] = useState<number>(d.threshold)
  const cache = useRef(new Map<string, SimScenario | null>())
  const [loaded, setLoaded] = useState<{ id: string; data: SimScenario | null } | null>(null)
  const animate = useMemo(() => canAnimate(), [])
  const sid = scenarioId(scen)

  useEffect(() => {
    let alive = true
    const hit = cache.current.get(sid)
    if (hit !== undefined) {
      setLoaded({ id: sid, data: hit })
      return
    }
    const file = manifest.scenarios.find((s) => s.id === sid)?.file
    const p = file ? loadSimScenario(file) : Promise.resolve(null)
    p.then((data) => {
      // 성공한 파일만 캐시: 일시 오류는 다음에 이 시나리오로 돌아올 때 다시 받는다
      if (data) cache.current.set(sid, data)
      if (alive) setLoaded({ id: sid, data })
    })
    return () => {
      alive = false
    }
  }, [sid, manifest])

  const data = loaded && loaded.id === sid ? loaded.data : undefined
  const ids = {
    A: strategyId("A", axesA, axesB),
    B: strategyId("B", axesA, axesB),
    A0: strategyId("A", { ...axesA, r1: 0 }, axesB),
    B0: strategyId("B", axesA, { ...axesB, r1: 0 }),
  }
  return (
    <>
    <SimSummary data={data} structure={structure} ids={ids} threshold={threshold} />
    <div className="mt-6 grid gap-4 text-left sm:mt-8 sm:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <SimControls
        manifest={manifest}
        structure={structure}
        setStructure={setStructure}
        axesA={axesA}
        setAxesA={setAxesA}
        axesB={axesB}
        setAxesB={setAxesB}
        scen={scen}
        setScen={setScen}
        threshold={threshold}
        setThreshold={setThreshold}
      />
      <div className="min-w-0 space-y-3">
        <SimResults data={data} structure={structure} ids={ids} threshold={threshold} animate={animate} nPaths={manifest.n_paths} />
        <SimConditions manifest={manifest} />
      </div>
    </div>
    </>
  )
}

export function Simulator() {
  // undefined = 불러오는 중, null = 실패
  const [manifest, setManifest] = useState<SimManifest | null | undefined>(undefined)
  useEffect(() => {
    let alive = true
    loadSimManifest().then((m) => {
      if (alive) setManifest(m)
    })
    return () => {
      alive = false
    }
  }, [])

  return (
    <section className="relative overflow-hidden border-b border-line px-4 py-10 sm:py-14" aria-labelledby="sim-title">
      <GridPattern
        width={32}
        height={32}
        className="fill-line/40 stroke-line [mask-image:radial-gradient(ellipse_at_top,white,transparent_70%)]"
      />
      <div className="relative mx-auto max-w-6xl">
        <div className="text-center">
          <p className="font-mono text-xs tracking-widest text-mint">FUEL HEDGE FLIGHT DECK</p>
          <h1 id="sim-title" className="mt-3 text-2xl font-semibold leading-snug break-keep sm:text-4xl">
            할증료가 막지 못하는 구간, 얼마를 내고 어디까지 막을까?
          </h1>
          <p className="mt-3 text-xs text-dim">{DISCLAIMER}</p>
        </div>
        {manifest === undefined && <p className="mt-8 text-center text-sm text-dim">시뮬레이터 불러오는 중…</p>}
        {manifest === null && <p className="mt-8 text-center text-sm text-amber">시뮬레이터 자료를 불러오지 못했습니다</p>}
        {manifest && <SimBody manifest={manifest} />}
      </div>
    </section>
  )
}
