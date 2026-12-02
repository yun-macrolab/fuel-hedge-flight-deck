import { useEffect, useState } from "react"
import { Footer } from "@/components/Footer"
import { IataCard } from "@/components/IataCard"
import { PriceChart } from "@/components/PriceChart"
import { SimulatorSlot } from "@/components/SimulatorSlot"
import { StatusBar } from "@/components/StatusBar"
import { loadMarket, type Market } from "@/lib/market"

export default function App({ today = new Date() }: { today?: Date }) {
  // undefined = 불러오는 중, null = 실패
  const [market, setMarket] = useState<Market | null | undefined>(undefined)

  useEffect(() => {
    let alive = true
    loadMarket().then((m) => {
      if (alive) setMarket(m)
    })
    return () => {
      alive = false
    }
  }, [])

  return (
    <div className="min-h-screen overflow-x-clip">
      <StatusBar market={market ?? null} today={today} loading={market === undefined} />
      <main>
        <SimulatorSlot />
        {market && <PriceChart market={market} />}
        <IataCard />
      </main>
      <Footer market={market ?? null} />
    </div>
  )
}
