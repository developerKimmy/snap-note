import Papa from 'papaparse'
import type { CardContent, CardType } from '../types.ts'

export interface CsvError {
  row: number // 엑셀에서 보이는 행 번호 (열 이름이 1행)
  message: string
}

export interface CsvResult {
  cards: CardContent[] // 과목 열이 없으면 subject는 빈 문자열
  errors: CsvError[]
}

type Row = Record<string, string>

const CARD_TYPES: readonly string[] = ['mcq', 'short', 'word', 'sentence']
const CHOICE_COLUMNS = ['choice1', 'choice2', 'choice3', 'choice4', 'choice5']

// 엑셀에서 저장한 한글 CSV는 UTF-8이 아니라 CP949(euc-kr)일 수 있다.
export function decodeCsv(buffer: ArrayBuffer): string {
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(buffer)
  } catch {
    return new TextDecoder('euc-kr').decode(buffer)
  }
}

// CSV에 id가 없을 때 쓰는 고정 키. 같은 출처의 같은 문제면 항상 같은 값이 나와서
// 파일을 다시 가져와도 카드가 중복되지 않는다.
function makeId(type: CardType, source: string, question: string): string {
  return [type, source, question]
    .map((part) => part.replace(/\s+/g, ' ').toLowerCase())
    .join(':')
}

function splitTags(text: string): string[] {
  const tags = text.split(',').map((tag) => tag.trim())
  return [...new Set(tags.filter(Boolean))]
}

// 기본 형식: id,type,subject,question,choice1~5,answer,explanation,tags,source
function fromStandard(row: Row): CardContent {
  const type = row.type
  if (!CARD_TYPES.includes(type)) {
    throw new Error(`type은 ${CARD_TYPES.join(', ')} 중 하나여야 합니다. (지금 값: "${type}")`)
  }

  const choices = CHOICE_COLUMNS.map((column) => row[column] ?? '')
  while (choices.at(-1) === '') choices.pop()

  const question = row.question
  const source = row.source ?? ''
  return {
    id: row.id || makeId(type as CardType, source, question),
    type: type as CardType,
    subject: row.subject ?? '',
    question,
    choices,
    answer: row.answer ?? '',
    explanation: row.explanation ?? '',
    tags: splitTags(row.tags ?? ''),
    source,
  }
}

// 단어장 형식: 단어,뜻,구분,분야,지문 문장 / 바꿔 말한 표현,약점,암기 상태,문항,출처
function fromWordList(row: Row): CardContent {
  const exampleColumn = Object.keys(row).find((name) => name.startsWith('지문 문장'))
  const source = row['출처'] ?? ''
  const number = row['문항'] ?? ''
  const isWeak = (row['약점'] ?? '').toUpperCase() === 'Y'

  return {
    // 문항 번호를 고쳐도 같은 카드로 남도록 id에는 출처까지만 쓴다.
    id: makeId('word', source, row['단어']),
    type: 'word',
    subject: '',
    question: row['단어'],
    choices: [],
    answer: row['뜻'],
    explanation: exampleColumn ? row[exampleColumn] : '',
    tags: splitTags([row['구분'], row['분야'], isWeak ? '약점' : ''].join(',')),
    source: [source, number && `${number}번`].filter(Boolean).join(' '),
  }
}

function checkCard(card: CardContent) {
  if (!card.question) throw new Error('문제(단어)가 비어 있습니다.')
  if (card.type !== 'sentence' && !card.answer) throw new Error('정답(뜻)이 비어 있습니다.')

  if (card.type === 'mcq') {
    if (card.choices.length < 2) throw new Error('객관식은 선택지가 2개 이상 있어야 합니다.')
    if (card.choices.includes('')) throw new Error('선택지 중간에 빈 칸이 있습니다.')
    const answer = Number(card.answer)
    if (!Number.isInteger(answer) || answer < 1 || answer > card.choices.length) {
      throw new Error(`정답은 1~${card.choices.length} 사이의 번호여야 합니다. (지금 값: "${card.answer}")`)
    }
  }
}

export function parseCsv(text: string): CsvResult {
  const firstLine = text.split(/\r?\n/, 1)[0]
  const parsed = Papa.parse<string[]>(text, {
    delimiter: firstLine.includes('\t') ? '\t' : ',',
  })

  const [headerCells = [], ...lines] = parsed.data
  const header = headerCells.map((name) => name.replace(/^﻿/, '').trim())

  let toCard: (row: Row) => CardContent
  if (header.includes('type') && header.includes('question')) toCard = fromStandard
  else if (header.includes('단어') && header.includes('뜻')) toCard = fromWordList
  else {
    return {
      cards: [],
      errors: [{ row: 1, message: '열 이름을 알아볼 수 없습니다. 첫 줄에 "type, question" 또는 "단어, 뜻" 열이 있어야 합니다.' }],
    }
  }

  const brokenQuotes = new Set(
    parsed.errors.filter((error) => error.type === 'Quotes').map((error) => error.row),
  )
  const cards: CardContent[] = []
  const errors: CsvError[] = []
  const rowById = new Map<string, number>()

  lines.forEach((line, index) => {
    const cells = line.map((cell) => cell.trim())
    if (cells.every((cell) => cell === '')) return

    const row = index + 2
    try {
      if (brokenQuotes.has(index + 1)) throw new Error('큰따옴표의 짝이 맞지 않습니다.')
      if (cells.length < header.length || cells.slice(header.length).some(Boolean)) {
        throw new Error(
          `칸 수가 맞지 않습니다. (${header.length}칸이어야 하는데 ${cells.length}칸) 쉼표가 들어간 값은 큰따옴표로 감싸 주세요.`,
        )
      }

      const card = toCard(Object.fromEntries(header.map((name, i) => [name, cells[i]])))
      checkCard(card)

      const sameRow = rowById.get(card.id)
      if (sameRow) throw new Error(`${sameRow}행과 같은 카드입니다.`)
      rowById.set(card.id, row)
      cards.push(card)
    } catch (error) {
      errors.push({ row, message: (error as Error).message })
    }
  })

  return { cards, errors }
}
