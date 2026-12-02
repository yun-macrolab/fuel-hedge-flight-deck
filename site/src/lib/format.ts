// 숫자·날짜 표기 도우미

export function fmtNumber(n: number, digits: number): string {
  return n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })
}

// 0은 부호 없이, 음수는 수학 기호 '−'(U+2212)로
export function fmtSigned(n: number, digits: number): string {
  const rounded = Number(n.toFixed(digits))
  if (rounded === 0) return fmtNumber(0, digits)
  return (rounded > 0 ? "+" : "−") + fmtNumber(Math.abs(rounded), digits)
}

// 관측일(YYYY-MM-DD, 한국 시간 자정 기준)이 오늘보다 days일 넘게 지났으면 오래된 자료
export function isStale(dateIso: string, today: Date, days = 7): boolean {
  const observed = new Date(`${dateIso}T00:00:00+09:00`).getTime()
  if (Number.isNaN(observed)) return true
  return Math.floor((today.getTime() - observed) / 86_400_000) > days
}
