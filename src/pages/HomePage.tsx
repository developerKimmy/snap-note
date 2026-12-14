import { Link } from 'react-router'

function HomePage() {
  return (
    <>
      <h1>오늘의 복습</h1>
      <p>아직 카드가 없습니다. CSV 파일을 가져오면 여기에 복습할 카드 수가 나옵니다.</p>
      <div className="actions">
        <Link to="/import" className="button primary">
          CSV 가져오기
        </Link>
        <Link to="/study" className="button">
          학습 화면 보기
        </Link>
      </div>
    </>
  )
}

export default HomePage
