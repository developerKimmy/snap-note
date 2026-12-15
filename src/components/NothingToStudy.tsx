// 오늘 풀 카드가 없을 때의 안내
function NothingToStudy({ nextDue }: { nextDue: string | undefined }) {
  const [, month, day] = nextDue?.split('-').map(Number) ?? []
  return (
    <p>
      오늘 풀 카드를 모두 풀었습니다.
      {nextDue && ` 다음 복습은 ${month}월 ${day}일입니다.`}
    </p>
  )
}

export default NothingToStudy
