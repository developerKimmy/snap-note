import { useLiveQuery } from 'dexie-react-hooks'
import { useState } from 'react'
import { Link } from 'react-router'
import NothingToStudy from '../components/NothingToStudy.tsx'
import StudySession from '../components/StudySession.tsx'
import { loadStudyData } from '../db/reviews.ts'
import type { CardState } from '../lib/leitner.ts'
import { pickCards } from '../lib/session.ts'
import type { Card } from '../types.ts'

const COUNTS = [10, 20, 30, Infinity]

function StudyPage() {
  const data = useLiveQuery(loadStudyData)
  const [count, setCount] = useState(20)
  const [subject, setSubject] = useState('')
  const [session, setSession] = useState<{ cards: Card[]; states: Map<string, CardState> } | null>(
    null,
  )

  if (session) {
    return <StudySession {...session} onClose={() => setSession(null)} />
  }

  if (!data) return <h1>학습</h1> // 불러오는 중

  if (data.cards.length === 0) {
    return (
      <>
        <h1>학습</h1>
        <p>아직 카드가 없습니다.</p>
        <div className="actions">
          <Link to="/import" className="button primary">
            CSV 가져오기
          </Link>
        </div>
      </>
    )
  }

  if (data.due.length + data.fresh.length === 0) {
    return (
      <>
        <h1>학습</h1>
        <NothingToStudy nextDue={data.nextDue} />
      </>
    )
  }

  const { states } = data
  const subjects = [...new Set(data.cards.map((card) => card.subject))].sort()
  const inSubject = (card: Card) => !subject || card.subject === subject
  const due = data.due.filter(inSubject)
  const fresh = data.fresh.filter(inSubject)
  const total = Math.min(count, due.length + fresh.length)

  return (
    <>
      <h1>학습</h1>
      <p>
        복습할 카드 {due.length}장, 새 카드 {fresh.length}장이 있습니다. 복습할 카드부터 넣고 남는
        자리를 새 카드로 채웁니다.
      </p>

      {subjects.length > 1 && (
        <div className="section">
          <label className="field">
            과목
            <select value={subject} onChange={(event) => setSubject(event.target.value)}>
              <option value="">전체</option>
              {subjects.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
        </div>
      )}

      <fieldset className="counts">
        <legend>이번에 풀 카드 수</legend>
        {COUNTS.map((value) => (
          <label key={value}>
            <input
              type="radio"
              name="count"
              checked={count === value}
              onChange={() => setCount(value)}
            />
            {value === Infinity ? '전체' : `${value}장`}
          </label>
        ))}
      </fieldset>

      <div className="actions">
        <button
          type="button"
          className="button primary"
          disabled={total === 0}
          onClick={() => setSession({ cards: pickCards(due, fresh, count), states })}
        >
          {total}장 시작
        </button>
      </div>
    </>
  )
}

export default StudyPage
