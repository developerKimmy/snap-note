// 띄어쓰기, 문장부호, 대소문자 차이는 무시하고 비교한다.
function normalize(text: string): string {
  return text.toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')
}

// 입력한 답이 정답과 같은지 본다. 정답에 뜻이 여러 개면(쉼표나 /로 구분) 하나만 써도 맞다.
// 괄호 안은 보충 설명으로 보고 쓰지 않아도 된다.
export function isSameAnswer(input: string, answer: string): boolean {
  const typed = normalize(input)
  if (!typed) return false
  const main = answer.replace(/\([^)]*\)/g, '')
  return [answer, main, ...main.split(/[,/]/)].some((text) => normalize(text) === typed)
}
