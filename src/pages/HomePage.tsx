import { useLiveQuery } from 'dexie-react-hooks'
import { Link } from 'react-router'
import { listCards } from '../db/cards.ts'

function HomePage() {
  const cards = useLiveQuery(listCards)

  if (!cards) return <h1>오늘의 복습</h1> // 불러오는 중

  if (cards.length === 0) {
    return (
      <>
        <h1>오늘의 복습</h1>
        <p>아직 카드가 없습니다. CSV 파일을 가져와 시작하세요.</p>
        <div className="actions">
          <Link to="/import" className="button primary">
            CSV 가져오기
          </Link>
        </div>
      </>
    )
  }

  return (
    <>
      <h1>오늘의 복습</h1>
      <p>카드 {cards.length}장이 저장되어 있습니다. 학습 기능은 준비 중입니다.</p>
      <div className="actions">
        <Link to="/cards" className="button primary">
          카드 목록 보기
        </Link>
      </div>
    </>
  )
}

export default HomePage
