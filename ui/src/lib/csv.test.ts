import { describe, expect, test } from 'vitest'
import { decodeCsv, parseCsv } from './csv.ts'

const STANDARD = 'id,type,subject,question,choice1,choice2,choice3,choice4,choice5,answer,explanation,tags,source'
const WORD_LIST = '단어,뜻,구분,분야,지문 문장 / 바꿔 말한 표현,약점,암기 상태,문항,출처'

describe('기본 형식', () => {
  test('객관식을 읽는다', () => {
    const { cards, errors } = parseCsv(
      `${STANDARD}\n"q-1","mcq","정보처리기사","계층이 아닌 것은?","물리","데이터링크","세션","커널","","4","커널은 OS 개념","네트워크,OSI","2024-1회"`,
    )
    expect(errors).toEqual([])
    expect(cards).toEqual([
      {
        id: 'q-1',
        type: 'mcq',
        subject: '정보처리기사',
        question: '계층이 아닌 것은?',
        choices: ['물리', '데이터링크', '세션', '커널'],
        answer: '4',
        explanation: '커널은 OS 개념',
        tags: ['네트워크', 'OSI'],
        source: '2024-1회',
      },
    ])
  })

  test('값 안의 쉼표, 따옴표, 줄바꿈을 지킨다', () => {
    const { cards } = parseCsv(`${STANDARD}\nw,word,토익,"a, ""b""\nc",,,,,,뜻,,,`)
    expect(cards[0].question).toBe('a, "b"\nc')
  })

  test.each([
    ['정답 번호가 범위 밖', 'q,mcq,s,문제,가,나,,,,3,,,', '1~2'],
    ['선택지 중간이 빔', 'q,mcq,s,문제,가,,다,,,1,,,', '빈 칸'],
    ['모르는 type', 'q,quiz,s,문제,,,,,,답,,,', 'type'],
    ['문제가 빔', 'q,word,s,,,,,,,답,,,', '문제'],
    ['정답이 빔', 'q,word,s,문제,,,,,,,,,', '정답'],
    ['칸이 모자람', 'q,word,s,문제', '칸 수'],
  ])('오류: %s', (_, line, message) => {
    const { cards, errors } = parseCsv(`${STANDARD}\n${line}`)
    expect(cards).toEqual([])
    expect(errors).toHaveLength(1)
    expect(errors[0].row).toBe(2)
    expect(errors[0].message).toContain(message)
  })

  test('문장은 정답이 없어도 된다', () => {
    expect(parseCsv(`${STANDARD}\n,sentence,s,외울 문장,,,,,,,,,`).errors).toEqual([])
  })
})

describe('단어장 형식', () => {
  test('단어 카드로 바꾼다', () => {
    const { cards, errors } = parseCsv(
      `${WORD_LIST}\nship out,"보내다, 출하하다",지문 어휘,장소·물류,"We ship out orders, always.",Y,외울 것,"12, 15",모의 1회`,
    )
    expect(errors).toEqual([])
    expect(cards).toEqual([
      {
        id: 'word:모의 1회:ship out',
        type: 'word',
        subject: '',
        question: 'ship out',
        choices: [],
        answer: '보내다, 출하하다',
        explanation: 'We ship out orders, always.',
        tags: ['지문 어휘', '장소·물류', '약점'],
        source: '모의 1회 12, 15번',
      },
    ])
  })

  test('뜻을 고쳐도 id가 그대로다', () => {
    const idOf = (meaning: string) =>
      parseCsv(`${WORD_LIST}\nship out,${meaning},,,,N,,12,모의 1회`).cards[0].id
    expect(idOf('보내다')).toBe(idOf('출하하다'))
  })
})

test('오류가 있는 행만 빼고 읽고, 빈 줄이 있어도 행 번호가 맞다', () => {
  const { cards, errors } = parseCsv('단어,뜻\na,에이\n\nb,\na,중복\nc,씨\n')
  expect(cards.map((card) => card.question)).toEqual(['a', 'c'])
  expect(errors.map((error) => error.row)).toEqual([4, 5])
})

test('열 이름이 다르면 알려 준다', () => {
  expect(parseCsv('foo,bar\n1,2').errors[0].row).toBe(1)
})

test('닫히지 않은 따옴표는 오류로 처리한다', () => {
  const { cards, errors } = parseCsv('단어,뜻\na,에이\nb,"비\nc,씨')
  expect(cards).toHaveLength(1)
  expect(errors[0].message).toContain('큰따옴표')
})

test('CP949 파일도 읽는다', () => {
  // "가"의 CP949 바이트
  expect(decodeCsv(new Uint8Array([0xb0, 0xa1]).buffer)).toBe('가')
  expect(decodeCsv(new TextEncoder().encode('가').buffer)).toBe('가')
})
