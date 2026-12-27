# snap-note 전체 흐름

> 틀린 문제에서 새 문제를 만들고, 풀고, 다시 틀린 문제로 돌아오는 순서를 대략 그린 문서.
> 그림은 mermaid라서 GitHub이나 mermaid를 지원하는 편집기에서 보인다.

- **작성일:** 2026-12-26
- **지금 하는 일:** 하네스(문제 만들기)가 모델에 덜 기대도록 구조를 다듬는 중

---

## 1. 전체 순서

틀린 문제를 모으고, 하네스가 새 문제를 만들고, 그 문제를 풀어서 다시 틀린 것만 다음 사이클로 넘긴다. 지금은 **② 문제 만들기**를 하고 있다.

```mermaid
flowchart LR
    A["① 오답 모으기<br/>틀린 문제를 JSON으로"]
    B["② 문제 만들기 (하네스)<br/>분석 → 생성 → 검증"]
    C["③ 풀기<br/>지금은 터미널 quiz<br/>나중에 앱"]
    D["④ 틀린 문제 고르기<br/>next_input.json"]

    A --> B --> C --> D
    D -- "다음 사이클" --> B

    classDef now fill:#ffd966,stroke:#b38600,stroke-width:3px,color:#000
    classDef done fill:#d9ead3,stroke:#6aa84f,color:#000
    classDef later fill:#eeeeee,stroke:#999999,color:#000,stroke-dasharray:4 3
    class B now
    class A,C,D done
```

| 단계 | 상태 | 파일 |
|---|---|---|
| ① 오답 모으기 | 직접 JSON으로 적는다 | `llm/harness/examples/input.json` |
| ② 문제 만들기 | **작업 중.** 돌아가지만 품질을 프롬프트에 기대고 있다 | `llm/runs/<시각>/passed.json` |
| ③ 풀기 | 터미널 `quiz`로 풀 수 있다. 앱은 아직 못 가져온다 | |
| ④ 틀린 문제 고르기 | `quiz`가 틀린 문제만 저장한다 | `llm/runs/<시각>/next_input.json` |

---

## 2. 문제 만들기(하네스) 안쪽

노란 칸은 LLM이 하는 일, 초록 칸은 코드가 하는 일이다. 지금은 LLM이 판단한 것을 코드가 **형식만** 확인한다. 내용이 맞는지(포인트, 함정, 정답이 하나뿐인지)는 LLM끼리 확인한다.

```mermaid
flowchart LR
    IN["틀린 문제"] --> AN["분석<br/>포인트, 틀린 이유"]
    AN --> GEN["생성<br/>새 문제 1개"]
    GEN --> CHK["형식 검사<br/>빈칸 1개, 보기 4개 …"]
    CHK -- 통과 --> SH["보기 섞기"]
    SH --> VER["검증<br/>정답 모르고 풀기"]
    VER --> CMP["정답 비교"]
    CMP -- 통과 --> OUT["passed.json"]
    CHK -- "실패: 이유 붙여 다시 (최대 3번)" --> GEN
    CMP -- "실패: 이유 붙여 다시 (최대 3번)" --> GEN

    classDef llm fill:#fff2cc,stroke:#bf9000,color:#000
    classDef code fill:#d9ead3,stroke:#6aa84f,color:#000
    class AN,GEN,VER llm
    class CHK,SH,CMP code
```

문제 하나당 이 과정을 3번 돌려 새 문제 3개를 만든다.

---

## 3. 진행 상황

```mermaid
flowchart TB
    S1["✓ 앱 기본 기능<br/>CSV 가져오기, 학습, 복습 일정"]
    S2["✓ 로컬 LLM API<br/>Qwen2.5-7B"]
    S3["✓ 하네스 뼈대<br/>생성, 검사, 재시도, 기록"]
    S4["✓ 검증 결과 1차<br/>통과 4개 중 1개 오답, 4개 모두 포인트 다름"]
    S5["✓ 모델 단독 기록 1차<br/>쓸 수 있는 문제 15/45"]
    S6["▶ 하네스 다듬기<br/>품질 규칙을 코드로 비교할 수 있게"]
    S7["앱에서 생성 문제 가져오기"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7

    classDef now fill:#ffd966,stroke:#b38600,stroke-width:3px,color:#000
    classDef done fill:#d9ead3,stroke:#6aa84f,color:#000
    classDef later fill:#eeeeee,stroke:#999999,color:#000,stroke-dasharray:4 3
    class S1,S2,S3,S4,S5 done
    class S6 now
    class S7 later
```

**지금 단계(하네스 다듬기)에서 할 수 있는 것.** 순서는 아직 정하지 않았다.

- 정답을 알고 있는 문제 묶음으로 검증 정확도 재기
- 빈칸에 보기를 넣은 문장을 코드로 만들고, 문장마다 맞는지 따로 묻기
- 보기 형태 라벨(명사 복수, 과거분사 등)을 붙여 포인트가 원본과 같은지 코드로 비교
- 제약 디코딩으로 출력 형식 자체를 막기

자세한 결과는 [하네스 검증 결과 (1차)](harness-verify-1.md), [모델 단독 기록 (1차)](model-baseline.md)에 있다.
