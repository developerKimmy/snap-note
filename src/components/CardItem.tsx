import type { ReactNode } from 'react'
import type { CardContent } from '../types.ts'

interface Props {
  card: CardContent
  children?: ReactNode // 오른쪽에 둘 버튼
}

function CardItem({ card, children }: Props) {
  const answer =
    card.type === 'mcq' ? `${card.answer}. ${card.choices[Number(card.answer) - 1]}` : card.answer

  return (
    <li className="card-item">
      <div className="card-body">
        <p className="card-question">{card.question}</p>
        {answer && <p className="card-answer">{answer}</p>}
        {card.explanation && <p className="card-note">{card.explanation}</p>}
        <p className="card-meta">{[...card.tags, card.source].filter(Boolean).join(' / ')}</p>
      </div>
      {children}
    </li>
  )
}

export default CardItem
