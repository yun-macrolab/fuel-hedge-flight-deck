import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

// Magic UI 컴포넌트가 쓰는 클래스 합치기 도우미(shadcn의 cn과 같은 모양)
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
