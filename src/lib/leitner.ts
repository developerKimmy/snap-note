import type { Review } from '../types.ts'

export interface CardState {
  box: number // 1~4
  due: string // 다음 복습일 (YYYY-MM-DD, 기기의 현지 날짜)
  lastCorrect: boolean
}

// 상자마다 며칠 뒤에 다시 볼지. 1번 상자는 1일, 4번 상자는 14일.
const BOX_DAYS = [1, 3, 7, 14]
export const LAST_BOX = BOX_DAYS.length

// 날짜끼리 글자로 비교할 수 있게 YYYY-MM-DD로 만든다.
export function toDay(date: Date, plusDays = 0): string {
  const day = new Date(date.getFullYear(), date.getMonth(), date.getDate() + plusDays)
  const month = String(day.getMonth() + 1).padStart(2, '0')
  return `${day.getFullYear()}-${month}-${String(day.getDate()).padStart(2, '0')}`
}

export function nextState(
  state: CardState | undefined,
  isCorrect: boolean,
  reviewedAt: Date,
): CardState {
  // 복습일 전에 미리 풀어서 맞힌 것으로는 상자를 올리지 않는다.
  if (isCorrect && state && toDay(reviewedAt) < state.due) {
    return { ...state, lastCorrect: true }
  }
  const box = isCorrect ? Math.min((state?.box ?? 1) + 1, LAST_BOX) : 1
  return { box, due: toDay(reviewedAt, BOX_DAYS[box - 1]), lastCorrect: isCorrect }
}

// 학습 기록을 처음부터 따라가며 카드별 상태를 계산한다. 기록이 없으면 새 카드다.
export function computeStates(reviews: Review[]): Map<string, CardState> {
  const states = new Map<string, CardState>()
  const ordered = reviews
    .filter((review) => review.is_first)
    .sort((a, b) => (a.reviewed_at + a.id < b.reviewed_at + b.id ? -1 : 1))

  for (const { card_id, is_correct, reviewed_at } of ordered) {
    states.set(card_id, nextState(states.get(card_id), is_correct, new Date(reviewed_at)))
  }
  return states
}
