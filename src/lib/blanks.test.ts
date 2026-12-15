import { describe, expect, test } from 'vitest'
import {
  blankCount,
  blankWeights,
  candidatesOf,
  gradeBlanks,
  pickBlanks,
  splitTyped,
  tokenize,
  type BlankAttempt,
} from './blanks.ts'

const words = (sentence: string) => tokenize(sentence).map((token) => token.word)

describe('나누기', () => {
  test('앞뒤 문장부호만 떼고 축약형과 하이픈 단어는 한 단어로 본다', () => {
    expect(words(`"I'm sure," she said; don't hand-deliver it.`)).toEqual([
      "I'm",
      'sure',
      'she',
      'said',
      "don't",
      'hand-deliver',
      'it',
    ])
  })

  test('관사와 be동사도 후보다', () => {
    expect(candidatesOf(tokenize('I am a girl'))).toEqual([0, 1, 2, 3])
  })

  test('문장부호만 있는 토큰과 괄호 안 메모는 후보가 아니다', () => {
    const tokens = tokenize('→ It is popular. (정답 보기) / Paid days off (NOT)')
    expect(candidatesOf(tokens).map((i) => tokens[i].word)).toEqual([
      'It',
      'is',
      'popular',
      'Paid',
      'days',
      'off',
    ])
  })
})

describe('개수', () => {
  test('1칸에서 시작해 마지막 상자에서는 전부 가린다', () => {
    expect([1, 2, 3, 4].map((box) => blankCount(box, 9))).toEqual([1, 2, 5, 9])
    expect(blankCount(2, 1)).toBe(1)
  })
})

describe('가중치', () => {
  const attempt = (blanks: number[], wrong_blanks: number[] = []): BlankAttempt => ({
    blanks,
    wrong_blanks,
  })

  test('기록이 없으면 모든 위치가 같다', () => {
    expect(new Set(blankWeights([0, 1, 2], []).values()).size).toBe(1)
  })

  test('직전 위치는 낮고, 오래 안 가린 위치와 틀린 위치는 높다', () => {
    // 0과 1은 같은 회차에 가렸고 1만 틀렸다. 2는 직전에 가렸고 3은 한 번도 안 가렸다.
    const weights = blankWeights([0, 1, 2, 3], [attempt([0, 1], [1]), attempt([2])])
    expect(weights.get(2)).toBeLessThan(weights.get(0)!) // 직전 < 오래전
    expect(weights.get(0)).toBeLessThan(weights.get(3)!) // 오래전 < 한 번도 안 가림
    expect(weights.get(0)).toBeLessThan(weights.get(1)!) // 틀린 적 없음 < 틀린 적 있음
  })

  test('회독을 거듭하면 모든 위치가 돌아간다', () => {
    const candidates = [0, 1, 2, 3, 4, 5]
    for (let trial = 0; trial < 20; trial++) {
      const history: BlankAttempt[] = []
      for (let round = 0; round < 12; round++) {
        history.push(attempt(pickBlanks(blankWeights(candidates, history), 1)))
      }
      expect(new Set(history.flatMap((item) => item.blanks)).size).toBe(6)
    }
  })

  test('짧은 문장이어도 직전 위치까지 써서 개수를 채운다', () => {
    const weights = blankWeights([0, 1], [attempt([0, 1])])
    expect(pickBlanks(weights, 2)).toEqual([0, 1])
  })

  test('같은 위치가 연달아 나오는 일이 드물다', () => {
    let repeats = 0
    for (let i = 0; i < 500; i++) {
      const previous = attempt([1])
      if (pickBlanks(blankWeights([0, 1, 2, 3], [previous]), 1)[0] === 1) repeats++
    }
    expect(repeats).toBeLessThan(40) // 가중치가 같으면 125번쯤 나온다
  })
})

describe('채점', () => {
  const tokens = tokenize('The cat saw the dog.')

  test('위치로 구분해서 채점한다', () => {
    const inputs = new Map([
      [0, 'the'],
      [3, 'a'],
    ])
    expect(gradeBlanks(tokens, [0, 3], inputs)).toEqual([3])
  })

  test('대소문자, 앞뒤 공백, 휴대폰 따옴표 차이는 무시한다', () => {
    const tokens = tokenize("I'm here")
    expect(gradeBlanks(tokens, [0], new Map([[0, ' I’M ']]))).toEqual([])
  })

  test('문장 전체를 쓰면 가린 위치에 순서대로 맞춘다', () => {
    const inputs = splitTyped([0, 1, 2, 3, 4], 'the cat saw a dog.')
    expect(gradeBlanks(tokens, [0, 1, 2, 3, 4], inputs)).toEqual([3])
    expect(gradeBlanks(tokens, [0, 1, 2, 3, 4], splitTyped([0, 1, 2, 3, 4], 'the cat'))).toEqual([
      2, 3, 4,
    ])
  })
})
