import { lazy, Suspense, useEffect, useState } from "react"
import { Altimeter } from "@/components/Altimeter"
import { Checklist } from "@/components/Checklist"
import { Footer } from "@/components/Footer"
import { IataCard } from "@/components/IataCard"
import { PriceChart } from "@/components/PriceChart"
import { Replay2026 } from "@/components/Replay2026"
import { Simulator } from "@/components/sim/Simulator"
import { StatusBar } from "@/components/StatusBar"
import { loadIata, type Iata } from "@/lib/iata"
import { loadMarket, type Market } from "@/lib/market"
import { loadSimManifest } from "@/lib/sim"

// 화면 아래 섹션: Animated Beam(motion 애니메이션 컴포넌트)을 첫 화면 번들에서 떼어 낸다
const LagRoute = lazy(() => import("@/components/LagRoute").then((m) => ({ default: m.LagRoute })))

export default function App({ today = new Date() }: { today?: Date }) {
  // undefined = 불러오는 중, null = 실패
  const [market, setMarket] = useState<Market | null | undefined>(undefined)
  const [iata, setIata] = useState<Iata | null>(null)
  const [simVersion, setSimVersion] = useState<string | undefined>(undefined)

  useEffect(() => {
    let alive = true
    loadMarket().then((m) => {
      if (alive) setMarket(m)
    })
    // IATA 스위치가 꺼져 있으면 파일이 없어 null → 링크 카드만
    loadIata().then((i) => {
      if (alive) setIata(i)
    })
    // 하단 크레딧의 판 번호(시뮬레이터와 같은 manifest, 브라우저 캐시로 한 번만 받음)
    loadSimManifest().then((m) => {
      if (alive && m) setSimVersion(`${m.version} · ${m.built}`)
    })
    return () => {
      alive = false
    }
  }, [])

  return (
    <div className="min-h-screen overflow-x-clip">
      <StatusBar market={market ?? null} today={today} loading={market === undefined} />
      <main>
        <Simulator />
        <Altimeter />
        <Suspense fallback={null}>
          <LagRoute />
        </Suspense>
        <Replay2026 />
        {market && <PriceChart market={market} />}
        <Checklist />
        <IataCard iata={iata} />
      </main>
      <Footer market={market ?? null} simVersion={simVersion} />
    </div>
  )
}
