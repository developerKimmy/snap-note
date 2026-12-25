import { useEffect, useState, type FormEvent } from 'react'
import { loadBlankHistory } from '../db/reviews.ts'
import {
  blankCount,
  blankWeights,
  candidatesOf,
  gradeBlanks,
  pickBlanks,
  splitTyped,
  tokenize,
  type Token,
} from '../lib/blanks.ts'
import { isSameAnswer } from '../lib/grade.ts'
import type { Card } from '../types.ts'

export interface BlankResult {
  blank_source: string
  blanks: number[]
  wrong_blanks: number[]
}

interface Props {
  card: Card
  box: number
  disabled: boolean
  onAnswer: (isCorrect: boolean, blankResult?: BlankResult) => void
}

// mcq: 선택지 고르기, blanks: 문장 빈칸 채우기, type: 답 입력, flip: 뒤집어 보고 스스로 채점
type Mode = 'mcq' | 'blanks' | 'type' | 'flip'

// right: 맞음, wrong: 틀림, check: 사용자가 판단해야 함
type Result = 'right' | 'wrong' | 'check'

const MESSAGES: Record<Result, string> = {
  right: '맞았습니다',
  wrong: '틀렸습니다',
  check: '맞았는지 직접 골라 주세요.',
}

const INPUT_PROPS = {
  autoComplete: 'off',
  autoCapitalize: 'off',
  autoCorrect: 'off',
  spellCheck: false,
}

// 외울 문장. 문장 카드는 문제 자체이고, 단어 카드는 지문 문장(해설 칸)이다.
function sentenceOf(card: Card): string {
  if (card.type === 'sentence') return card.question
  if (card.type === 'word') return card.explanation
  return ''
}

function modeOf(card: Card): Mode {
  if (card.type === 'mcq') return 'mcq'
  if (candidatesOf(tokenize(sentenceOf(card))).length > 0) return 'blanks'
  return card.type === 'short' ? 'type' : 'flip'
}

function focus(element: HTMLElement | null) {
  element?.focus()
}

interface Blanks {
  tokens: Token[]
  positions: number[]
}

function StudyCard({ card, box, disabled, onAnswer }: Props) {
  const mode = modeOf(card)
  const sentence = sentenceOf(card)
  const [blanks, setBlanks] = useState<Blanks | null>(null)
  const [result, setResult] = useState<Result | null>(null)
  const [wrongBlanks, setWrongBlanks] = useState<number[]>([])
  const [choice, setChoice] = useState<number | null>(null)
  const [answer, setAnswer] = useState('') // 답 입력, 또는 문장 전체 쓰기
  const [inputs, setInputs] = useState<Map<number, string>>(new Map())

  // 카드가 나올 때마다 지난 기록을 보고 새로 빈칸을 뽑는다. 같은 학습 안에서 다시 나와도 새로 뽑는다.
  useEffect(() => {
    if (mode !== 'blanks') return
    let active = true
    void loadBlankHistory(card.id, sentence).then((history) => {
      if (!active) return
      const tokens = tokenize(sentence)
      const candidates = candidatesOf(tokens)
      const weights = blankWeights(candidates, history)
      setBlanks({ tokens, positions: pickBlanks(weights, blankCount(box, candidates.length)) })
    })
    return () => {
      active = false
    }
  }, [card.id, sentence, box, mode])

  if (mode === 'blanks' && !blanks) return <div className="study-card" /> // 기록 불러오는 중

  const isWholeSentence =
    blanks !== null && blanks.positions.length === candidatesOf(blanks.tokens).length
  const hasInput =
    mode === 'blanks' && !isWholeSentence
      ? [...inputs.values()].some((text) => text.trim())
      : answer.trim() !== ''

  function choose(number: number) {
    setChoice(number)
    setResult(number === Number(card.answer) ? 'right' : 'wrong')
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (result || !hasInput) return
    if (mode === 'type') {
      setResult(isSameAnswer(answer, card.answer) ? 'right' : 'check')
    } else if (blanks) {
      const typed = isWholeSentence ? splitTyped(blanks.positions, answer) : inputs
      const wrong = gradeBlanks(blanks.tokens, blanks.positions, typed)
      setInputs(typed)
      setWrongBlanks(wrong)
      setResult(wrong.length === 0 ? 'right' : 'wrong')
    }
  }

  function giveUp() {
    if (blanks) setWrongBlanks(blanks.positions)
    setResult(mode === 'flip' ? 'check' : 'wrong')
  }

  function finish(isCorrect: boolean) {
    onAnswer(
      isCorrect,
      blanks
        ? { blank_source: sentence, blanks: blanks.positions, wrong_blanks: wrongBlanks }
        : undefined,
    )
  }

  function renderBlank(token: Token, position: number) {
    if (!result) {
      if (isWholeSentence) return <span className="blank short" aria-label="빈칸" role="img" />
      return (
        <input
          {...INPUT_PROPS}
          className="blank"
          aria-label={`빈칸 ${blanks!.positions.indexOf(position) + 1}`}
          value={inputs.get(position) ?? ''}
          onChange={(event) => setInputs(new Map(inputs).set(position, event.target.value))}
          autoFocus={position === blanks!.positions[0]}
        />
      )
    }
    if (!wrongBlanks.includes(position)) return <mark className="right">{token.word}</mark>
    const typed = inputs.get(position)?.trim()
    return (
      <>
        {typed && <del>{typed}</del>}
        <mark className="wrong">{token.word}</mark>
      </>
    )
  }

  const meta = [...card.tags, card.source].filter(Boolean).join(' / ')
  const showAnswer = result !== null && mode !== 'blanks'

  return (
    <form className="study-card" onSubmit={handleSubmit}>
      {mode === 'blanks' ? (
        <>
          {/* 단어 카드는 단어와 뜻을, 문장 카드는 해설(번역)을 힌트로 보여 준다. */}
          {card.type === 'sentence' ? (
            card.explanation && <p className="study-hint">{card.explanation}</p>
          ) : (
            <p className="study-hint">
              <strong>{card.question}</strong> {card.answer}
            </p>
          )}
          <p className="study-question">
            {blanks!.tokens.map((token, i) => (
              <span key={i}>
                {token.before}
                {blanks!.positions.includes(i) ? renderBlank(token, i) : token.word}
                {token.after}{' '}
              </span>
            ))}
          </p>
        </>
      ) : (
        <p className="study-question">{card.question}</p>
      )}

      {mode === 'mcq' && (
        <ol className="choices">
          {card.choices.map((text, i) => {
            const number = i + 1
            const isAnswer = result !== null && number === Number(card.answer)
            const isWrong = result === 'wrong' && number === choice
            return (
              <li key={number}>
                <button
                  type="button"
                  className={`choice ${isAnswer ? 'right' : ''} ${isWrong ? 'wrong' : ''}`}
                  onClick={() => choose(number)}
                  disabled={result !== null}
                >
                  {number}. {text}
                  {isAnswer && ' (정답)'}
                  {isWrong && ' (내가 고른 답)'}
                </button>
              </li>
            )
          })}
        </ol>
      )}

      {!result && (mode === 'type' || isWholeSentence) && (
        <label className="field study-input">
          {isWholeSentence ? '빈칸을 순서대로 모두 쓰세요' : '답'}
          {isWholeSentence ? (
            <textarea
              {...INPUT_PROPS}
              rows={3}
              value={answer}
              onChange={(event) => setAnswer(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault()
                  event.currentTarget.form?.requestSubmit()
                }
              }}
              autoFocus
            />
          ) : (
            <input
              {...INPUT_PROPS}
              value={answer}
              onChange={(event) => setAnswer(event.target.value)}
              autoFocus
            />
          )}
        </label>
      )}

      {result && (
        // 결과가 나타나면 초점을 옮겨서, 키보드는 Tab으로 바로 버튼에 갈 수 있게 한다.
        <div className="study-answer" tabIndex={-1} ref={result === 'right' ? undefined : focus}>
          <p className={`study-result ${result}`}>
            {mode === 'blanks' && result === 'wrong'
              ? `${blanks!.positions.length}칸 중 ${wrongBlanks.length}칸을 틀렸습니다`
              : MESSAGES[result]}
          </p>
          {mode === 'type' && <p>내 답: {answer}</p>}
          {showAnswer && card.answer && mode !== 'mcq' && (
            <p className="card-question">정답: {card.answer}</p>
          )}
          {showAnswer && card.explanation && <p className="card-note">{card.explanation}</p>}
          {meta && <p className="card-meta">{meta}</p>}
        </div>
      )}

      <div className="study-actions">
        {!result && mode === 'flip' && (
          <button type="button" className="button primary" onClick={giveUp} autoFocus>
            정답 보기
          </button>
        )}
        {!result && (mode === 'type' || mode === 'blanks') && (
          <>
            <button type="button" className="button" onClick={giveUp}>
              모르겠음
            </button>
            <button type="submit" className="button primary" disabled={!hasInput}>
              확인
            </button>
          </>
        )}
        {result === 'check' && (
          <>
            <button type="button" className="button" onClick={() => finish(false)} disabled={disabled}>
              틀림
            </button>
            <button type="button" className="button" onClick={() => finish(true)} disabled={disabled}>
              맞음
            </button>
          </>
        )}
        {(result === 'right' || result === 'wrong') && (
          <button
            type="button"
            className="button primary"
            onClick={() => finish(result === 'right')}
            disabled={disabled}
            autoFocus={result === 'right'}
          >
            다음
          </button>
        )}
      </div>
    </form>
  )
}

export default StudyCard
