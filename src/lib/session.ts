export function shuffle<T>(items: T[]): T[] {
  const result = [...items]
  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[result[i], result[j]] = [result[j], result[i]]
  }
  return result
}

// 이번 학습에서 풀 카드를 고른다. 복습할 카드를 먼저 넣고, 남는 자리를 새 카드로 채운다.
export function pickCards<T>(due: T[], fresh: T[], count: number): T[] {
  return shuffle([...due, ...shuffle(fresh)].slice(0, count))
}

// 맨 앞 카드를 푼 뒤의 순서. 맞히면 빠지고, 틀리면 3~5장 뒤로 들어간다.
export function advance<T>(queue: T[], isCorrect: boolean): T[] {
  const [current, ...rest] = queue
  if (isCorrect) return rest
  const gap = 3 + Math.floor(Math.random() * 3)
  return [...rest.slice(0, gap), current, ...rest.slice(gap)]
}
