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
