import { computeStates, toDay, type CardState } from '../lib/leitner.ts'
import type { BlankAttempt } from '../lib/blanks.ts'
import type { Card, Review } from '../types.ts'
import { listCards } from './cards.ts'
import { db } from './db.ts'

export interface StudyData {
  cards: Card[]
  states: Map<string, CardState>
  due: Card[] // 오늘까지 복습해야 하는 카드. 오래 밀린 것부터
  fresh: Card[] // 한 번도 풀지 않은 새 카드
  nextDue: string | undefined // 오늘 이후 가장 가까운 복습일
}

export async function loadStudyData(): Promise<StudyData> {
  const [cards, reviews] = await Promise.all([listCards(), db.reviews.toArray()])
  const states = computeStates(reviews)
  const today = toDay(new Date())
  const dueOf = (card: Card) => states.get(card.id)?.due ?? ''

  const studied = cards
    .filter((card) => states.has(card.id))
    .sort((a, b) => dueOf(a).localeCompare(dueOf(b)))
  const later = studied.find((card) => dueOf(card) > today)

  return {
    cards,
    states,
    due: studied.filter((card) => dueOf(card) <= today),
    fresh: cards.filter((card) => !states.has(card.id)),
    nextDue: later && dueOf(later),
  }
}

export async function addReview(
  review: Pick<
    Review,
    'card_id' | 'session_id' | 'is_first' | 'is_correct' | 'blank_source' | 'blanks' | 'wrong_blanks'
  >,
): Promise<void> {
  await db.reviews.add({
    ...review,
    id: crypto.randomUUID(),
    reviewed_at: new Date().toISOString(),
    created_at: null,
  })
}

// 이 문장으로 낸 빈칸 기록(오래된 것부터). 문장이 바뀌면 위치가 어긋나므로 같은 문장의 기록만 쓴다.
export async function loadBlankHistory(cardId: string, sentence: string): Promise<BlankAttempt[]> {
  const reviews = await db.reviews.where('card_id').equals(cardId).sortBy('reviewed_at')
  return reviews.flatMap((review) =>
    review.blank_source === sentence && review.blanks
      ? [{ blanks: review.blanks, wrong_blanks: review.wrong_blanks ?? [] }]
      : [],
  )
}
