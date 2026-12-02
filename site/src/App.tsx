import { useEffect, useState } from "react"
import { Altimeter } from "@/components/Altimeter"
import { Footer } from "@/components/Footer"
import { IataCard } from "@/components/IataCard"
import { PriceChart } from "@/components/PriceChart"
import { Simulator } from "@/components/sim/Simulator"
import { StatusBar } from "@/components/StatusBar"
import { loadIata, type Iata } from "@/lib/iata"
import { loadMarket, type Market } from "@/lib/market"

export default function App({ today = new Date() }: { today?: Date }) {
  // undefined = 불러오는 중, null = 실패
  const [market, setMarket] = useState<Market | null | undefined>(undefined)
  const [iata, setIata] = useState<Iata | null>(null)

  useEffect(() => {
    let alive = true
    loadMarket().then((m) => {
      if (alive) setMarket(m)
    })
    // IATA 스위치가 꺼져 있으면 파일이 없어 null → 링크 카드만
    loadIata().then((i) => {
      if (alive) setIata(i)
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
        {market && <PriceChart market={market} />}
        <IataCard iata={iata} />
      </main>
      <Footer market={market ?? null} />
    </div>
  )
}
