import type { Card, CardContent } from '../types.ts'
import { db } from './db.ts'

export interface ImportPlan {
  added: CardContent[]
  changed: CardContent[]
  same: CardContent[]
}

export async function listCards(): Promise<Card[]> {
  return db.cards.filter((card) => card.deleted_at === null).toArray()
}

function hasSameContent(a: CardContent, b: CardContent): boolean {
  return (
    a.type === b.type &&
    a.subject === b.subject &&
    a.question === b.question &&
    a.answer === b.answer &&
    a.explanation === b.explanation &&
    a.source === b.source &&
    JSON.stringify([a.choices, a.tags]) === JSON.stringify([b.choices, b.tags])
  )
}

// 저장된 카드와 비교해 추가할 것, 바뀐 것, 그대로인 것으로 나눈다.
export async function planImport(cards: CardContent[]): Promise<ImportPlan> {
  const saved = await db.cards.bulkGet(cards.map((card) => card.id))
  const plan: ImportPlan = { added: [], changed: [], same: [] }

  cards.forEach((card, i) => {
    const old = saved[i]
    if (!old || old.deleted_at) plan.added.push(card)
    else if (hasSameContent(old, card)) plan.same.push(card)
    else plan.changed.push(card)
  })
  return plan
}

export async function importCards(cards: CardContent[]): Promise<ImportPlan> {
  return db.transaction('rw', db.cards, async () => {
    const plan = await planImport(cards)
    await db.cards.bulkPut(
      [...plan.added, ...plan.changed].map((card) => ({
        ...card,
        updated_at: null,
        deleted_at: null,
      })),
    )
    return plan
  })
}

// 실제로 지우지 않고 표시만 한다. 그래야 나중에 다른 기기에도 삭제를 알릴 수 있다.
export async function deleteCard(id: string): Promise<void> {
  await db.cards.update(id, { deleted_at: new Date().toISOString() })
}
