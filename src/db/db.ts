import { Dexie, type EntityTable } from 'dexie'
import type { Card } from '../types.ts'

// 기기 안 DB. 'id, subject'는 빠르게 찾을 때 쓰는 필드만 적은 것이고, 나머지 필드도 저장된다.
export const db = new Dexie('snap-note') as Dexie & {
  cards: EntityTable<Card, 'id'>
}

db.version(1).stores({
  cards: 'id, subject',
})
