// 숫자 애니메이션을 써도 되는지: 동작 줄이기 설정이 없고, 브라우저가 필요한 API를 갖췄을 때만
export function canAnimate(): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false
  if (typeof window.IntersectionObserver === "undefined") return false
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches
}

// Number Ticker 스프링: 원본(감쇠비 약 3)보다 빨리 정확한 값에 멈추고 넘치지 않는다(감쇠비 약 1.1)
export const TICKER_SPRING = { stiffness: 120, damping: 24 } as const
