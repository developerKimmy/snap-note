import { LAST_BOX } from './leitner.ts'

export interface Token {
  before: string // 단어 앞의 문장부호
  word: string // 문장부호를 뗀 단어. 문장부호만 있는 토큰이면 빈 문자열
  after: string // 단어 뒤의 문장부호
  candidate: boolean // 빈칸으로 가릴 수 있는지
}

// 문장을 띄어쓰기로 나눈다. 앞뒤 문장부호만 떼므로 I'm, don't, sea-based는 한 단어다.
// 괄호 안은 "(정답 보기)" 같은 메모라서 가리지 않는다.
export function tokenize(sentence: string): Token[] {
  let depth = 0
  return sentence
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .map((text) => {
      const [, before, word, after] = text.match(/^([^\p{L}\p{N}]*)(.*?)([^\p{L}\p{N}]*)$/u)!
      const opens = text.split('(').length - 1
      const closes = text.split(')').length - 1
      const inParens = depth > 0 || opens > 0
      depth = Math.max(0, depth + opens - closes)
      return { before, word, after, candidate: word !== '' && !inParens }
    })
}

export function candidatesOf(tokens: Token[]): number[] {
  return tokens.flatMap((token, i) => (token.candidate ? [i] : []))
}

// 상자 번호에 따라 가릴 개수. 1칸 → 2칸 → 절반 → 전부(문장 전체 쓰기)
export function blankCount(box: number, candidates: number): number {
  const counts = [1, 2, Math.ceil(candidates / 2), candidates]
  return Math.min(candidates, counts[Math.min(box, LAST_BOX) - 1])
}

export interface BlankAttempt {
  blanks: number[] // 가린 위치
  wrong_blanks: number[] // 그중 틀린 위치
}

interface PositionStats {
  lastAttempt: number // 마지막으로 가린 회차
  wrong: number // 틀린 횟수
}

// 지난 기록(오래된 것부터)을 보고 위치마다 가중치를 준다.
export function blankWeights(candidates: number[], history: BlankAttempt[]): Map<number, number> {
  const stats = new Map<number, PositionStats>()
  history.forEach((attempt, round) => {
    for (const position of attempt.blanks) {
      const old = stats.get(position)
      stats.set(position, { lastAttempt: round, wrong: old?.wrong ?? 0 })
    }
    for (const position of attempt.wrong_blanks) {
      const old = stats.get(position)
      if (old) old.wrong++
    }
  })

  const rounds = history.length
  return new Map(
    candidates.map((position) => {
      const stat = stats.get(position)
      // 몇 회차 동안 안 가렸는지. 한 번도 안 가렸으면 가장 오래된 것으로 본다.
      const since = stat ? rounds - stat.lastAttempt : rounds + 1
      const recentPenalty = since === 1 ? 0.1 : 1 // 직전에 가린 위치는 피한다
      return [position, since * since * (1 + (stat?.wrong ?? 0)) * recentPenalty]
    }),
  )
}

// 가중치에 따라 겹치지 않게 count개를 고른다. 가중치가 0인 위치는 없어서 후보가 모자라지 않는다.
export function pickBlanks(
  weights: Map<number, number>,
  count: number,
  random = Math.random,
): number[] {
  const pool = [...weights]
  const picked: number[] = []
  while (picked.length < count && pool.length > 0) {
    const total = pool.reduce((sum, [, weight]) => sum + weight, 0)
    let target = random() * total
    let index = pool.findIndex(([, weight]) => (target -= weight) < 0)
    if (index === -1) index = pool.length - 1
    picked.push(pool[index][0])
    pool.splice(index, 1)
  }
  return picked.sort((a, b) => a - b)
}

export function isSameWord(typed: string, word: string): boolean {
  const normalize = (text: string) => text.trim().toLowerCase().replace(/[‘’]/g, "'")
  return normalize(typed) === normalize(word)
}

// 위치별로 채점해서 틀린 위치를 돌려준다.
export function gradeBlanks(tokens: Token[], blanks: number[], inputs: Map<number, string>): number[] {
  return blanks.filter((position) => !isSameWord(inputs.get(position) ?? '', tokens[position].word))
}

// 문장 전체 쓰기: 입력한 문장을 같은 방식으로 나눠 가린 위치에 순서대로 맞춘다.
export function splitTyped(blanks: number[], typed: string): Map<number, string> {
  const words = tokenize(typed)
    .map((token) => token.word)
    .filter(Boolean)
  return new Map(blanks.map((position, i) => [position, words[i] ?? '']))
}
