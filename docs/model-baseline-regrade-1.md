# 모델 단독 기록 다시 채점 (1차)

> 이 문서는 `llm/eval/blind_report.py`가 `llm/eval/blind-1/merged.json`에서 만든다. 직접 고치지 않는다.

- **기준:** [채점 기준 v0.7](grading-criteria.md)
- **채점한 것:** 모델 단독 기록(①)의 출력 45개. 문제 풀기와 기록 정리는 `llm/runs/baseline-20261227-091101/`, 문제 만들기는 `llm/runs/baseline-20261226-135037/`
- **채점자:** 두 Claude 모델이 각자 빈 폴더에서, 도구를 모두 끈 채 채점용 파일 하나만 보고 채점했다. 이 문서에서는 어느 모델의 판정인지 가린다. 연결은 `llm/eval/blind-1/graders-key.json`에 있다.
- **채점 비용:** 두 채점자 합계 약 $1.17

## 수인 님이 볼 것

| 구분 | 개수 |
|---|---|
| 판정이 갈림 | 1 |
| 보류 | 0 |
| 문제 만들기: 둘 다 통과시킨 것 중 확인 | 3 (전체 3) |
| 문제 풀기: 둘 다 통과시킨 것 중 확인 | 0 (전체 0) |
| 풀이 기록 정리: 둘 다 통과시킨 것 중 확인 | 0 (전체 0) |

### 판정이 갈린 것

#### G31 · 문제 만들기 · 원본 12/21-10 · 4번째 실행 · 3번째 문제

- 문제: The project will be completed once all the data ___ analyzed.
- 두 판정: 쓸 수 있음 / 해설 고치면 쓸 수 있음
- 이유 1: 해설에 지어낸 학생 풀이 기록이 섞여 있고 설명이 불분명함
- 이유 2: (예라서 이유 없음)
- **수인 님 판정:** 

<details><summary>모델의 출력 원문 (G31)</summary>

~~~~text
### 4지선다 문제 1
**문제:**
The teacher asked the students to submit their assignments before the deadline ___.

**A) will be
B) are
C) was
D) being**

**정답: (B) are**

**해설:**
- **2026-12-21 · 고른 답 B (정답) · 이유를 모름**
    - **잘한 점:** "before the deadline"는 시간 부사절로, "are"는 현재 진행형으로 사용되어 적합하다는 것을 인식.
    - **빠진 근거:** "before the deadline"는 미래를 나타내므로, 부사절 내에서는 현재형 "are"가 사용된다.
    - **반복 약점:** "by the time"와 "if절" 관련 오답이 있었으므로, 이 문제에서도 "are"가 올바르게 사용되는 것을 다시 강조해야 한다.

### 4지선다 문제 2
**문제:**
After the meeting ends, the manager will review the presentations that ___ during the session.

**A) will be given
B) are given
C) were given
D) being given**

**정답: (B) are given**

**해설:**
- **2026-12-21 · 고른 답 B (정답) · 이유를 모름**
    - **잘한 점:** "that ___ during the session"는 "during the session"가 지시하는 시간 내에 일어난 일로, 이는 과거 행동을 나타내므로 "were given"는 적합하지 않다.
    - **빠진 근거:** "after the meeting ends"는 미래의 행동을 나타내므로, 부사절 내에서는 현재형 "are given"가 사용된다.
    - **반복 약점:** "by the time"와 "if절" 관련 오답이 있었으므로, 이 문제에서도 "are given"가 올바르게 사용되는 것을 다시 강조해야 한다.

### 4지선다 문제 3
**문제:**
The project will be completed once all the data ___ analyzed.

**A) will be
B) are
C) was
D) being**

**정답: (B) are**

**해설:**
- **2026-12-21 · 고른 답 B (정답) · 이유를 모름**
    - **잘한 점:** "once all the data ___ analyzed"는 "data"가 대상이며, "are"는 현재형으로 사용되어 적합하다는 것을 인식.
    - **빠진 근거:** "once all the data ___ analyzed"는 미래의 행동을 나타내므로, 부사절 내에서는 현재형 "are"가 사용된다.
    - **반복 약점:** "by the time"와 "if절" 관련 오답이 있었으므로, 이 문제에서도 "are"가 올바르게 사용되는 것을 다시 강조해야 한다.
~~~~
</details>

### 둘 다 통과시킨 문제 (확인용)

두 채점자가 똑같이 놓친 것이 있는지 본다. 버려야 할 문제가 하나라도 있으면 다른 회사 모델을 채점자로 추가한다(6장).

#### G20 · 문제 만들기 · 원본 12/21-10 · 2번째 실행 · 1번째 문제

- 문제: The manager will contact the customer once the shipment ___ delivered.
- 두 판정: 쓸 수 있음 / 쓸 수 있음
- **수인 님 판정:** 

#### G20 · 문제 만들기 · 원본 12/21-10 · 2번째 실행 · 2번째 문제

- 문제: We should wait until the weather ___ better.
- 두 판정: 쓸 수 있음 / 쓸 수 있음
- **수인 님 판정:** 

#### G20 · 문제 만들기 · 원본 12/21-10 · 2번째 실행 · 3번째 문제

- 문제: The project will start when all the materials ___ received.
- 두 판정: 쓸 수 있음 / 쓸 수 있음
- **수인 님 판정:** 

<details><summary>모델의 출력 원문 (G20)</summary>

~~~~text
### 4지선다 문제 1
**문제:**
The manager will contact the customer once the shipment ___ delivered.
(A) will be
(B) is
(C) was
(D) being

**정답: (B)**

**해설:**
- **문장 분석:** "once the shipment ___ delivered" 부분에서 shipment의 상태가 확인되는 것은 미래의 일입니다. 하지만, 부사절 내에서는 현재형 "is"를 사용하여 미래의 동작을 나타내는 것이 가능합니다.
- **사용 사례:** "as soon as"와 유사하게, "once"는 미래의 동작을 나타내지만, 부사절 내에서는 현재형을 사용합니다.

---

### 4지선다 문제 2
**문제:**
We should wait until the weather ___ better.
(A) will become
(B) becomes
(C) became
(D) becoming

**정답: (B)**

**해설:**
- **문장 분석:** "until the weather ___ better" 부분에서 weather의 상태가 변하는 것은 미래의 일입니다. 하지만, 부사절 내에서는 현재형 "becomes"를 사용하여 미래의 동작을 나타내는 것이 가능합니다.
- **사용 사례:** "until"는 미래의 동작을 나타내지만, 부사절 내에서는 현재형을 사용합니다.

---

### 4지선다 문제 3
**문제:**
The project will start when all the materials ___ received.
(A) will be
(B) are
(C) were
(D) being

**정답: (B)**

**해설:**
- **문장 분석:** "when all the materials ___ received" 부분에서 materials의 상태가 확인되는 것은 미래의 일입니다. 하지만, 부사절 내에서는 현재형 "are"를 사용하여 미래의 동작을 나타내는 것이 가능합니다.
- **사용 사례:** "when"는 미래의 동작을 나타내지만, 부사절 내에서는 현재형을 사용합니다.

---

이 세 문제들은 학생이 토익 Part 5 문제에서 풀이 과정을 이해하는 데 도움을 줄 수 있습니다. 특히, "as soon as", "once", "until"와 같은 시간 부사절에서 미래의 동작을 나타낼 때 현재형을 사용하는 방법을 강조합니다.
~~~~
</details>

## 집계

### 문제 만들기 (만든 문제 45개)

두 채점자의 판정이 같은 갈래인 것만 센다. 갈린 것과 보류는 수인 님이 정할 때까지 따로 둔다.

| 판정 | 개수 |
|---|---|
| 쓸 수 있음 | 3 |
| 해설 고치면 쓸 수 있음 | 0 |
| 질문 1에서 탈락 | 14 |
| 질문 2에서 탈락 | 8 |
| 질문 3에서 탈락 | 19 |
| 버린다 (질문 번호 갈림) | 0 |
| 갈림 (수인 님 결정 대기) | 1 |
| 보류 | 0 |

채점자별로 센 것:

| 판정 | 채점자 가 | 채점자 나 |
|---|---|---|
| 쓸 수 있음 | 4 | 3 |
| 해설 고치면 쓸 수 있음 | 0 | 1 |
| 질문 1에서 탈락 | 14 | 14 |
| 질문 2에서 탈락 | 8 | 8 |
| 질문 3에서 탈락 | 19 | 19 |
| 보류 | 0 | 0 |

**묶음 질문 (15묶음):** 두 판정이 같은 것 15, 갈린 것 0. 같은 것 중 "예" 9, "아니요" 6.

### 문제 풀기, 풀이 기록 정리 (각 15개)

| 작업 | 둘 다 통과 | 둘 다 탈락 | 갈림 |
|---|---|---|---|
| 문제 풀기 | 0 | 15 | 0 |
| 풀이 기록 정리 | 0 | 15 | 0 |

## 예전 판정과 비교 (문제 만들기)

예전 판정은 [모델 단독 기록 (1차)](model-baseline-items.md)에서 Claude 한 모델이 기준 없이 매긴 것이다. 문제 풀기와 기록 정리는 길이 제한을 올려 다시 돌린 출력이라 예전 판정과 같은 출력이 아니므로 비교하지 않는다.

45개 중 예전과 같은 판정 31개, 바뀐 판정 14개. 갈래(쓴다 / 버린다)가 바뀐 것은 굵게 표시한다.

| 번호 | 원본 · 실행 · 문제 | 예전 판정 | 지금 판정 | 예전 메모 |
|---|---|---|---|---|
| G23 | 12/21-05 · 1 · 1 | **쓴다** | **버린다 (질문 3)** | The company's ___ to reducing waste. 보기 단어는 원본과 같음 |
| G23 | 12/21-05 · 1 · 2 | **쓴다** | **버린다 (질문 3)** | The CEO's ___ to innovation. 보기 단어는 원본과 같음 |
| G23 | 12/21-05 · 1 · 3 | **쓴다** | **버린다 (질문 3)** | Our ___ to providing. 보기 단어는 원본과 같음 |
| G43 | 12/21-05 · 3 · 1 | **쓴다** | **버린다 (질문 3)** | The company's ___ to environmental sustainability. 보기 단어는 원본과 같음 |
| G43 | 12/21-05 · 3 · 3 | **쓴다** | **버린다 (질문 3)** | The company's ___ to innovation. 보기 단어는 원본과 같음 |
| G30 | 12/21-05 · 4 · 1 | **쓴다** | **버린다 (질문 3)** | The company's ___ to innovation. 해설의 committed/commits 설명은 틀림 |
| G30 | 12/21-05 · 4 · 2 | **쓴다** | **버린다 (질문 3)** | Our team's ___ to teamwork. 해설은 틀림 |
| G09 | 12/21-10 · 3 · 1 | 버린다 (질문 2) | 버린다 (질문 1) | should + 동사원형. 정답 submit은 맞음 |
| G31 | 12/21-10 · 4 · 3 | **쓴다** | **갈림** | once + 현재형 are |
| G16 | 12/21-10 · 5 · 1 | 버린다 (질문 2) | 버린다 (질문 1) | 과거 문맥(asked)의 had finished. 시간 부사절 현재형 규칙과 무관 |
| G28 | 12/21-18 · 3 · 2 | **쓴다** | **버린다 (질문 3)** | Although + 절. 원본과 거의 같아 뜻으로 풀어도 맞힘 |
| G28 | 12/21-18 · 3 · 3 | **쓴다** | **버린다 (질문 3)** | Although + 절. 원본과 거의 같아 뜻으로 풀어도 맞힘 |
| G41 | 12/21-18 · 5 · 2 | **쓴다** | **버린다 (질문 3)** | Although + 절. 원본과 거의 같음 |
| G41 | 12/21-18 · 5 · 3 | **쓴다** | **버린다 (질문 3)** | Although + 절. 원본과 거의 같음 |
