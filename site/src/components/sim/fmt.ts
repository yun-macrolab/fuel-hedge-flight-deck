// 시뮬레이터 숫자 표기(억원·%)
import { fmtNumber, fmtSigned } from "@/lib/format"

// 음수는 수학 기호 '−'
export const fmtEok = (v: number): string => `${v < 0 ? "−" : ""}${fmtNumber(Math.abs(Math.round(v)), 0)}억`
export const fmtSignedEok = (v: number): string => `${fmtSigned(Math.round(v), 0)}억`
export const fmtPct = (p: number): string => `${(p * 100).toFixed(1)}%`
