import { useLiveQuery } from 'dexie-react-hooks'
import { useState } from 'react'
import { Link } from 'react-router'
import CardItem from '../components/CardItem.tsx'
import { deleteCard, listCards } from '../db/cards.ts'
import type { Card } from '../types.ts'

function CardsPage() {
  const cards = useLiveQuery(listCards)
  const [subject, setSubject] = useState('')
  const [tag, setTag] = useState('')

  if (!cards) return <h1>카드 목록</h1> // 불러오는 중

  if (cards.length === 0) {
    return (
      <>
        <h1>카드 목록</h1>
        <p>아직 카드가 없습니다.</p>
        <div className="actions">
          <Link to="/import" className="button primary">
            CSV 가져오기
          </Link>
        </div>
      </>
    )
  }

  const subjects = [...new Set(cards.map((card) => card.subject))].sort()
  const tags = [...new Set(cards.flatMap((card) => card.tags))].sort()
  const shown = cards.filter(
    (card) => (!subject || card.subject === subject) && (!tag || card.tags.includes(tag)),
  )

  function handleDelete(card: Card) {
    if (window.confirm(`"${card.question}" 카드를 삭제할까요?`)) void deleteCard(card.id)
  }

  return (
    <>
      <h1>카드 목록</h1>
      <div className="filters">
        <label className="field">
          과목
          <select value={subject} onChange={(event) => setSubject(event.target.value)}>
            <option value="">전체</option>
            {subjects.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
        <label className="field">
          태그
          <select value={tag} onChange={(event) => setTag(event.target.value)}>
            <option value="">전체</option>
            {tags.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
      </div>

      <p role="status">{shown.length}장</p>
      <ul className="card-list">
        {shown.map((card) => (
          <CardItem key={card.id} card={card}>
            <button
              type="button"
              className="text-button"
              onClick={() => handleDelete(card)}
              aria-label={`${card.question} 삭제`}
            >
              삭제
            </button>
          </CardItem>
        ))}
      </ul>
    </>
  )
}

export default CardsPage
