import { Dexie, type EntityTable } from 'dexie'
import type { Card, Review } from '../types.ts'

// 기기 안 DB. 'id, subject'는 빠르게 찾을 때 쓰는 필드만 적은 것이고, 나머지 필드도 저장된다.
export const db = new Dexie('snap-note') as Dexie & {
  cards: EntityTable<Card, 'id'>
  reviews: EntityTable<Review, 'id'>
}

db.version(1).stores({
  cards: 'id, subject',
})

// 저장 구조를 바꿀 때는 위를 고치지 않고 버전을 추가한다. 이미 저장된 데이터는 유지된다.
db.version(2).stores({
  reviews: 'id, card_id',
})
