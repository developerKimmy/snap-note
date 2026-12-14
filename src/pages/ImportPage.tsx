import { useLiveQuery } from 'dexie-react-hooks'
import { useState, type ChangeEvent } from 'react'
import { Link } from 'react-router'
import CardItem from '../components/CardItem.tsx'
import { importCards, listCards, planImport, type ImportPlan } from '../db/cards.ts'
import { decodeCsv, parseCsv, type CsvResult } from '../lib/csv.ts'

const PREVIEW_COUNT = 5

function ImportPage() {
  const [result, setResult] = useState<CsvResult | null>(null)
  const [subject, setSubject] = useState('')
  const [done, setDone] = useState<ImportPlan | null>(null)
  const [failure, setFailure] = useState('')
  const [saving, setSaving] = useState(false)

  const needsSubject = result?.cards.some((card) => !card.subject) ?? false
  const cards =
    result?.cards.map((card) => ({ ...card, subject: card.subject || subject.trim() })) ?? []

  const savedCards = useLiveQuery(listCards)
  const subjects = [...new Set(savedCards?.map((card) => card.subject))]
  const plan = useLiveQuery(() => planImport(cards), [result, subject])

  async function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target
    const file = input.files?.[0]
    if (!file) return
    setDone(null)
    setFailure('')
    setResult(null)
    try {
      setResult(parseCsv(decodeCsv(await file.arrayBuffer())))
    } catch {
      setFailure('파일을 읽지 못했습니다. 파일을 다시 골라 주세요.')
    }
    input.value = '' // 같은 파일을 고쳐서 다시 골라도 동작하게 한다.
  }

  async function handleSave() {
    setSaving(true)
    setFailure('')
    try {
      setDone(await importCards(cards))
      setResult(null)
      // 브라우저가 저장 공간을 마음대로 비우지 않도록 요청한다.
      void navigator.storage?.persist?.()
    } catch {
      setFailure('저장하지 못했습니다. 기기의 저장 공간을 확인한 뒤 다시 시도해 주세요.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <h1>가져오기</h1>
      <p>CSV 파일을 고르면 내용을 먼저 보여 줍니다. 저장을 눌러야 카드가 추가됩니다.</p>

      <div className="actions">
        <label className="button file-button">
          CSV 파일 고르기
          <input type="file" accept=".csv,.tsv,text/csv" onChange={handleFile} />
        </label>
      </div>

      {failure && (
        <p className="notice error" role="alert">
          {failure}
        </p>
      )}

      {done && (
        <div className="notice" role="status">
          <p>
            저장했습니다. 새 카드 {done.added.length}장, 내용이 바뀐 카드 {done.changed.length}장,
            그대로인 카드 {done.same.length}장입니다.
          </p>
          <Link to="/cards">카드 목록 보기</Link>
        </div>
      )}

      {result && result.errors.length > 0 && (
        <section className="notice error">
          <h2>읽지 못한 행 {result.errors.length}개</h2>
          <ul>
            {result.errors.map((error) => (
              <li key={error.row}>
                {error.row}행: {error.message}
              </li>
            ))}
          </ul>
        </section>
      )}

      {result && cards.length === 0 && result.errors.length === 0 && (
        <p className="notice">파일에 카드가 없습니다.</p>
      )}

      {cards.length > 0 && (
        <section className="section">
          <h2>카드 {cards.length}장을 읽었습니다</h2>
          {plan && (
            <p>
              새 카드 {plan.added.length}장, 내용이 바뀐 카드 {plan.changed.length}장, 그대로인 카드{' '}
              {plan.same.length}장
            </p>
          )}

          {needsSubject && (
            <label className="field">
              과목 (파일에 과목이 없어서 직접 정해야 합니다)
              <input
                value={subject}
                onChange={(event) => setSubject(event.target.value)}
                list="subjects"
                placeholder="예: 토익"
              />
              <datalist id="subjects">
                {subjects.map((name) => (
                  <option key={name} value={name} />
                ))}
              </datalist>
            </label>
          )}

          <div className="actions">
            <button
              type="button"
              className="button primary"
              onClick={handleSave}
              disabled={saving || (needsSubject && !subject.trim())}
            >
              {cards.length}장 저장
            </button>
          </div>

          <h3>미리보기</h3>
          <ul className="card-list">
            {cards.slice(0, PREVIEW_COUNT).map((card) => (
              <CardItem key={card.id} card={card} />
            ))}
          </ul>
          {cards.length > PREVIEW_COUNT && <p>그 밖에 {cards.length - PREVIEW_COUNT}장</p>}
        </section>
      )}
    </>
  )
}

export default ImportPage
