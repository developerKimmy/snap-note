import { useLiveQuery } from 'dexie-react-hooks'
import { Link } from 'react-router'
import NothingToStudy from '../components/NothingToStudy.tsx'
import { loadStudyData } from '../db/reviews.ts'

function HomePage() {
  const data = useLiveQuery(loadStudyData)

  if (!data) return <h1>오늘의 복습</h1> // 불러오는 중

  if (data.cards.length === 0) {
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

  if (data.due.length + data.fresh.length === 0) {
    return (
      <>
        <h1>오늘의 복습</h1>
        <NothingToStudy nextDue={data.nextDue} />
      </>
    )
  }

  return (
    <>
      <h1>오늘의 복습</h1>
      <dl className="summary">
        <div>
          <dt>복습할 카드</dt>
          <dd>{data.due.length}장</dd>
        </div>
        <div>
          <dt>새 카드</dt>
          <dd>{data.fresh.length}장</dd>
        </div>
      </dl>
      <div className="actions">
        <Link to="/study" className="button primary">
          학습하기
        </Link>
      </div>
    </>
  )
}

export default HomePage
