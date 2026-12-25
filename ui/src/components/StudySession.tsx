import { useState } from 'react'
import { addReview } from '../db/reviews.ts'
import type { BlankResult } from './StudyCard.tsx'
import type { CardState } from '../lib/leitner.ts'
import { advance } from '../lib/session.ts'
import type { Card } from '../types.ts'
import CardItem from './CardItem.tsx'
import StudyCard from './StudyCard.tsx'

interface Props {
  cards: Card[]
  states: Map<string, CardState>
  onClose: () => void
}

// 학습 한 판. 카드를 한 장씩 보여 주고, 끝나면 결과를 보여 준다.
function StudySession({ cards, states, onClose }: Props) {
  const [sessionId] = useState(() => crypto.randomUUID())
  const [queue, setQueue] = useState(cards)
  const [turn, setTurn] = useState(0)
  const [firstResults, setFirstResults] = useState<Map<string, boolean>>(new Map())
  const [stopped, setStopped] = useState(false)
  const [saving, setSaving] = useState(false)
  const [failed, setFailed] = useState(false)

  const card = queue[0]

  async function handleAnswer(isCorrect: boolean, blankResult?: BlankResult) {
    if (saving) return
    setSaving(true)
    setFailed(false)
    try {
      const isFirst = !firstResults.has(card.id)
      await addReview({
        card_id: card.id,
        session_id: sessionId,
        is_first: isFirst,
        is_correct: isCorrect,
        ...blankResult,
      })
      if (isFirst) setFirstResults(new Map(firstResults).set(card.id, isCorrect))
      setQueue(advance(queue, isCorrect))
      setTurn(turn + 1)
    } catch {
      setFailed(true)
    } finally {
      setSaving(false)
    }
  }

  if (!card || stopped) {
    const wrongCards = cards.filter((item) => firstResults.get(item.id) === false)
    return (
      <>
        <h1>학습 결과</h1>
        <p>
          {firstResults.size}장을 풀어 {firstResults.size - wrongCards.length}장을 한 번에
          맞혔습니다.
        </p>
        <div className="actions">
          <button type="button" className="button primary" onClick={onClose}>
            이어서 학습
          </button>
        </div>
        {wrongCards.length > 0 && (
          <section className="section">
            <h2>틀린 카드 {wrongCards.length}장</h2>
            <p>내일 다시 나옵니다.</p>
            <ul className="card-list">
              {wrongCards.map((item) => (
                <CardItem key={item.id} card={item} />
              ))}
            </ul>
          </section>
        )}
      </>
    )
  }

  const finished = cards.length - queue.length
  return (
    <>
      <h1 className="visually-hidden">학습</h1>
      <div className="study-top">
        <progress value={finished} max={cards.length} aria-label="진행" />
        <span>
          {finished} / {cards.length}
        </span>
        <button type="button" className="text-button" onClick={() => setStopped(true)}>
          그만하기
        </button>
      </div>
      {firstResults.has(card.id) && <p>아까 틀린 카드입니다.</p>}
      <StudyCard
        key={turn}
        card={card}
        box={states.get(card.id)?.box ?? 1}
        disabled={saving}
        onAnswer={handleAnswer}
      />
      {failed && (
        <p className="notice error" role="alert">
          기록을 저장하지 못했습니다. 다시 눌러 주세요.
        </p>
      )}
    </>
  )
}

export default StudySession
