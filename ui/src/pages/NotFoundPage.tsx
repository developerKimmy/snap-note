import { Link } from 'react-router'

function NotFoundPage() {
  return (
    <>
      <h1>없는 화면입니다</h1>
      <p>주소가 바뀌었거나 잘못 입력되었습니다.</p>
      <div className="actions">
        <Link to="/" className="button">
          홈으로
        </Link>
      </div>
    </>
  )
}

export default NotFoundPage
