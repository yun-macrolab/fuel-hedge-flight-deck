// 숫자 애니메이션을 써도 되는지: 동작 줄이기 설정이 없고, 브라우저가 필요한 API를 갖췄을 때만
export function canAnimate(): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false
  if (typeof window.IntersectionObserver === "undefined") return false
  return !window.matchMedia("(prefers-reduced-motion: reduce)").matches
}
