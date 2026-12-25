import { describe, expect, test } from 'vitest'
import type { Review } from '../types.ts'
import { computeStates, toDay } from './leitner.ts'
import { advance, pickCards } from './session.ts'

let count = 0
function review(day: number, is_correct: boolean, is_first = true, hour = 12): Review {
  return {
    id: String(count++).padStart(4, '0'),
    card_id: 'c',
    session_id: 's',
    is_first,
    is_correct,
    reviewed_at: new Date(2026, 0, day, hour).toISOString(),
    created_at: null,
  }
}
const stateOf = (...reviews: Review[]) => computeStates(reviews).get('c')

describe('복습 일정', () => {
  test('새 카드를 맞히면 3일 뒤, 틀리면 1일 뒤', () => {
    expect(stateOf(review(1, true))).toEqual({ box: 2, due: '2026-01-04', lastCorrect: true })
    expect(stateOf(review(1, false))).toEqual({ box: 1, due: '2026-01-02', lastCorrect: false })
  })

  test('계속 맞히면 3일, 7일, 14일 간격이고 14일에서 멈춘다', () => {
    const reviews = [review(1, true), review(4, true), review(11, true), review(25, true)]
    expect(reviews.map((_, i) => stateOf(...reviews.slice(0, i + 1))?.due)).toEqual([
      '2026-01-04',
      '2026-01-11',
      '2026-01-25',
      '2026-02-08',
    ])
  })

  test('틀리면 1번 상자로 돌아간다', () => {
    expect(stateOf(review(1, true), review(4, true), review(11, false))?.box).toBe(1)
  })

  test('복습일 전에 맞히면 일정은 그대로고 오답에서만 빠진다', () => {
    expect(stateOf(review(1, false), review(1, true, true, 15))).toEqual({
      box: 1,
      due: '2026-01-02',
      lastCorrect: true,
    })
  })

  test('같은 학습에서 다시 푼 결과는 반영하지 않는다', () => {
    expect(stateOf(review(1, false), review(1, true, false, 15))?.lastCorrect).toBe(false)
  })

  test('기록이 섞여 들어와도 푼 시각 순서로 계산한다', () => {
    const first = review(1, true)
    const second = review(4, false)
    expect(stateOf(second, first)?.box).toBe(1)
  })

  test('밤늦게 틀린 카드도 다음 날 나온다', () => {
    expect(stateOf(review(31, false, true, 23))?.due).toBe('2026-02-01')
    expect(toDay(new Date(2026, 1, 1, 0, 1))).toBe('2026-02-01')
  })
})

describe('학습 순서', () => {
  test('복습할 카드를 먼저 넣고 새 카드로 채운다', () => {
    const picked = pickCards(['d1', 'd2'], ['n1', 'n2', 'n3'], 3)
    expect(picked).toHaveLength(3)
    expect(picked).toEqual(expect.arrayContaining(['d1', 'd2']))
    expect(pickCards(['d1'], ['n1'], Infinity)).toHaveLength(2)
  })

  test('맞히면 빠지고, 틀리면 3~5장 뒤에 다시 나온다', () => {
    const queue = [0, 1, 2, 3, 4, 5, 6, 7]
    expect(advance(queue, true)).toEqual([1, 2, 3, 4, 5, 6, 7])
    for (let i = 0; i < 50; i++) {
      const next = advance(queue, false)
      expect(next).toHaveLength(8)
      expect([3, 4, 5]).toContain(next.indexOf(0))
    }
    expect(advance([0, 1], false)).toEqual([1, 0])
    expect(advance([0], false)).toEqual([0])
  })
})
