import { fireEvent, render, screen, within } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"
import { SIM_MANIFEST, SIM_P0, SIM_P20 } from "@/test/simSample"
import { Simulator } from "./Simulator"

afterEach(() => vi.unstubAllGlobals())

function stub({ p20 = true, p20FailsOnce = false } = {}) {
  let failed = false
  const body = (url: string) => {
    if (url.endsWith("manifest.json")) return SIM_MANIFEST
    if (url.endsWith("v53-j0-p0.json")) return SIM_P0
    if (url.endsWith("v53-j0-p20.json") && p20FailsOnce && !failed) {
      failed = true
      return null
    }
    if (url.endsWith("v53-j0-p20.json") && p20) return SIM_P20
    return null
  }
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const b = body(url)
    return b ? { ok: true, json: async () => b } : { ok: false, status: 404, json: async () => ({}) }
  }))
}

const tile = (name: string | RegExp) => screen.getByRole("group", { name })
const press = (group: string, name: string) =>
  fireEvent.click(within(screen.getByRole("group", { name: group })).getByRole("button", { name }))

test("renders default A", async () => {
  stub()
  render(<Simulator />)
  expect(await screen.findByText("620")).toBeInTheDocument()
  expect(screen.getByRole("radio", { name: /A안/ })).toHaveAttribute("aria-checked", "true")
  expect(within(tile("P95 초과 비용")).getByText("620")).toBeInTheDocument()
  // 비용·수취를 콜스프레드 몫과 ① 몫으로 나눈다(① 없는 같은 칸과의 차이)
  expect(within(tile("비용")).getByText("콜스프레드 45억 + ① 230억")).toBeInTheDocument()
  expect(within(tile("평균 수취")).getByText("갭 커버 44억(최대 240억) + ① 206억")).toBeInTheDocument()
  expect(within(tile("P95 초과 비용")).getByText(/① 없이 1,529억/)).toBeInTheDocument()
  expect(screen.getByText("할증료가 막지 못하는 구간, 얼마를 내고 어디까지 막을까?")).toBeInTheDocument()
})

test("switching to B shows put cost", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  fireEvent.click(screen.getByRole("radio", { name: /B안/ }))
  expect(within(tile("P95 초과 비용")).getByText("630")).toBeInTheDocument()
  expect(within(tile("비용")).getByText("최대 지급 201억 · 평균 지급 26억 · ① 선지급 231억")).toBeInTheDocument()
})

test("non-zero-cost B shows residual", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  fireEvent.click(screen.getByRole("radio", { name: /B안/ }))
  press("풋 매도 행사가", "12/10만")
  expect(within(tile("비용")).getByText("제로코스트 아님: 콜스프레드 잔여 69억")).toBeInTheDocument()
  expect(within(tile("비용")).getByText(/① 선지급 231억/)).toBeInTheDocument()
})

test("axes persist per structure", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  press("수량 배율", "1.5×")
  expect(within(tile("P95 초과 비용")).getByText("601")).toBeInTheDocument()
  fireEvent.click(screen.getByRole("radio", { name: /B안/ }))
  expect(within(screen.getByRole("group", { name: "수량 배율" })).getByRole("button", { name: "1×" })).toHaveAttribute("aria-pressed", "true")
  expect(screen.getByText("A안 P95 601억")).toBeInTheDocument()
  fireEvent.click(screen.getByRole("radio", { name: /A안/ }))
  expect(within(screen.getByRole("group", { name: "수량 배율" })).getByRole("button", { name: "1.5×" })).toHaveAttribute("aria-pressed", "true")
})

test("scenario 404 keeps controls", async () => {
  stub({ p20: false })
  render(<Simulator />)
  await screen.findByText("620")
  press("아시아 프리미엄", "+$20")
  expect(await screen.findByText("이 시나리오 자료를 불러오지 못했습니다")).toBeInTheDocument()
  expect(screen.getByRole("radiogroup", { name: "구조" })).toBeInTheDocument()
  press("아시아 프리미엄", "+$0")
  expect(await screen.findByText("620")).toBeInTheDocument()
})

test("threshold switch changes probability label", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  expect(tile("1,000억 초과 확률")).toBeInTheDocument()
  press("임계치", "1,500억")
  expect(tile("1,500억 초과 확률")).toBeInTheDocument()
})

test("histogram ends are open", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  const fig = screen.getByRole("img", { name: /분포/ })
  expect(within(fig).getByText(/≤/)).toBeInTheDocument()
  expect(within(fig).getByText(/≥/)).toBeInTheDocument()
})

test("conditions box lists manifest conditions", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  expect(screen.getByText("숫자의 조건")).toBeInTheDocument()
  expect(screen.getByText("조건 하나(지어낸 문장)")).toBeInTheDocument()
})

test("manifest failure keeps title and disclaimer", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 404, json: async () => ({}) }))
  render(<Simulator />)
  expect(await screen.findByText("시뮬레이터 자료를 불러오지 못했습니다")).toBeInTheDocument()
  expect(screen.getByText("교육용 예시 · 투자 권유 아님 · 제주항공과 무관")).toBeInTheDocument()
})

test("a one-time scenario failure is retried, not cached", async () => {
  stub({ p20FailsOnce: true })
  render(<Simulator />)
  await screen.findByText("620")
  press("아시아 프리미엄", "+$20")
  expect(await screen.findByText("이 시나리오 자료를 불러오지 못했습니다")).toBeInTheDocument()
  press("아시아 프리미엄", "+$0")
  await screen.findByText("620")
  press("아시아 프리미엄", "+$20")
  expect(await screen.findByText("580")).toBeInTheDocument()
})

test("phone summary above the controls shows the current result", async () => {
  stub()
  render(<Simulator />)
  await screen.findByText("620")
  expect(screen.getByTestId("sim-summary")).toHaveTextContent("A안 P95 620억 · 헤지 없음 1,700억 · 1,000억 초과 0.4%")
})
