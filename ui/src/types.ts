export type CardType = 'mcq' | 'short' | 'word' | 'sentence'

// CSV에서 읽은 카드 내용
export interface CardContent {
  id: string
  type: CardType
  subject: string
  question: string
  choices: string[]
  answer: string
  explanation: string
  tags: string[]
  source: string
}

// 기기 안 DB에 저장하는 카드
export interface Card extends CardContent {
  updated_at: string | null // 서버가 채운다. 동기화 전에는 null
  deleted_at: string | null // 값이 있으면 삭제된 카드
}

// 카드를 한 번 푼 기록. 추가만 하고 고치거나 지우지 않는다.
export interface Review {
  id: string
  card_id: string
  session_id: string
  is_first: boolean // 그 학습에서 이 카드를 처음 푼 것인지
  is_correct: boolean
  reviewed_at: string
  // 빈칸 문제일 때만: 어떤 문장에서 어느 위치(단어 순번)를 가렸고 어디를 틀렸는지
  blank_source?: string
  blanks?: number[]
  wrong_blanks?: number[]
  created_at: string | null // 서버가 채운다. 동기화 전에는 null
}
