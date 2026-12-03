import { useEffect, useRef, useState } from "react"
import { canAnimate } from "@/lib/motion"
import { cn } from "@/lib/utils"

// 공항 출발 전광판 스타일 표: 검은 바탕 + 앰버 고정폭 글자. 처음 화면에 들어올 때 한 번 글자 칸이 뒤집힌다
export interface BoardColumn {
  key: string
  label: string
  chars: number
  align?: "left" | "right"
  phone?: "hide" | "only"
}

export interface BoardRow {
  id: string
  status?: "cap" | "now" | "up" | "down"
  cells: Record<string, string>
}

const GLYPHS = "0123456789$~▲▼+−ABCDEFGHJKLMNPRSTUVWXYZ"
const phoneClass = (p?: "hide" | "only") => (p === "hide" ? "hidden sm:table-cell" : p === "only" ? "sm:hidden" : "")

// 최종 글자를 보여 주다가, 화면에 처음 들어오면 잠깐 섞인 글자에서 왼쪽부터 최종 글자로 맞춰 간다
function Flap({ text, active, delay }: { text: string; active: boolean; delay: number }) {
  const [shown, setShown] = useState(text)
  useEffect(() => {
    if (!active) {
      setShown(text)
      return
    }
    let step = 0
    let timer: ReturnType<typeof setInterval> | null = null
    const start = setTimeout(() => {
      timer = setInterval(() => {
        step += 1
        const settled = Math.floor(step / 2)
        if (settled >= text.length) {
          setShown(text)
          if (timer) clearInterval(timer)
          return
        }
        setShown(
          Array.from(text)
            .map((c, i) => (i < settled || c === " " ? c : GLYPHS[(i * 7 + step * 13) % GLYPHS.length]))
            .join(""),
        )
      }, 35)
    }, delay)
    return () => {
      clearTimeout(start)
      if (timer) clearInterval(timer)
    }
  }, [text, active, delay])
  return <>{shown}</>
}

const STATUS_CLASS: Record<NonNullable<BoardRow["status"]>, string> = {
  cap: "text-amber",
  up: "text-amber",
  down: "text-mint",
  now: "text-amber outline outline-1 -outline-offset-1 outline-amber/70",
}

export function DepartureBoard({ title, columns, rows, caption }: {
  title: string
  columns: BoardColumn[]
  rows: BoardRow[]
  caption?: string
}) {
  const ref = useRef<HTMLTableElement>(null)
  const [flip, setFlip] = useState(false)
  useEffect(() => {
    const el = ref.current
    if (!el || !canAnimate()) return
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) {
        setFlip(true)
        io.disconnect()
      }
    })
    io.observe(el)
    return () => io.disconnect()
  }, [])

  return (
    <div className="overflow-x-auto rounded-lg border border-line bg-black/80 p-3 shadow-inner">
      <table ref={ref} aria-label={title} className="w-full border-separate border-spacing-y-1 font-mono text-xs sm:text-sm">
        <caption className="mb-2 text-left font-mono text-[0.7rem] tracking-[0.2em] text-amber">{title}</caption>
        <thead>
          <tr>
            {columns.map((c) => (
              <th
                key={c.key}
                scope="col"
                className={cn("px-1 pb-1 font-normal break-keep text-dim", c.align === "right" ? "text-right" : "text-left", phoneClass(c.phone))}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, ri) => (
            <tr key={r.id} data-row={r.id} data-status={r.status} className={cn("text-amber/90", r.status && STATUS_CLASS[r.status])}>
              {columns.map((c) => (
                <td
                  key={c.key}
                  className={cn("bg-panel/70 px-1 py-0.5 whitespace-nowrap tabular-nums", c.align === "right" ? "text-right" : "text-left", phoneClass(c.phone))}
                  style={{ minWidth: `${c.chars}ch` }}
                >
                  <Flap text={r.cells[c.key] ?? ""} active={flip} delay={ri * 60} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {caption && <p className="mt-2 text-[0.7rem] text-dim">{caption}</p>}
    </div>
  )
}
