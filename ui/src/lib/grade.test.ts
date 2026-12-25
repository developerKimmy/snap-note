import { expect, test } from 'vitest'
import { isSameAnswer } from './grade.ts'

test.each([
  ['연속으로', '연속으로', '똑같음'],
  ['여러협력 매장에 배포', '여러 협력 매장에 배포', '띄어쓰기 차이'],
  ['입항', '(배가) 부두에 대다, 입항', '뜻 하나만 씀'],
  ['부두에 대다', '(배가) 부두에 대다, 입항', '괄호 생략'],
  ['배가 부두에 대다, 입항', '(배가) 부두에 대다, 입항', '전부 씀'],
  ['조립', '조립하다 / 조립', '/로 구분한 뜻'],
  ['고려하여', '~을 고려하여, ~ 때문에', null],
  ['을 고려하여', '~을 고려하여, ~ 때문에', '물결표 생략'],
  ['if you decide', '= If you decide ~ (if 생략 도치)', '대소문자와 기호'],
  ['할인', '평균 가격의 일부만 (할인, 무료 아님)', null],
  ['', '연속으로', null],
  ['~', '연속으로', null],
])('"%s" / "%s" (%s)', (input, answer, reason) => {
  expect(isSameAnswer(input, answer)).toBe(reason !== null)
})
