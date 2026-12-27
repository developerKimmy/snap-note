# llm

로컬 LLM(기본: `Qwen/Qwen2.5-7B-Instruct-AWQ`)을 올려 두고 질문에 답하는 FastAPI 서버.

## 실행

```bash
conda activate harness   # 반드시 활성화 (AWQ 커널 빌드에 환경의 ninja가 필요)
cd llm
uvicorn app.main:app --port 8000
```

- 모델은 Hugging Face 로컬 캐시에서만 읽는다 (인터넷에서 받지 않음).
- 서버가 뜰 때 모델을 올리느라 10초 남짓 걸린다. 처음 한 번은 커널 빌드로 더 걸릴 수 있다.
- GPU 메모리를 약 5.2GB 쓴다 (RTX 3060 Laptop 6GB 기준으로 빠듯함).

## API

API 문서: http://localhost:8000/docs

### `POST /ask`

```bash
curl -X POST localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "apple의 뜻은?", "max_new_tokens": 128}'
```

| 필드 | 기본값 | 설명 |
|---|---|---|
| `question` | (필수) | 질문 |
| `system` | 없음 | 시스템 프롬프트 |
| `max_new_tokens` | 512 | 답변 최대 토큰 수 (1~2048) |
| `temperature` | 0.7 | 0이면 항상 같은 답 |

응답: `answer`, `model`, `input_tokens`, `output_tokens`, `elapsed_ms`

- 입력이 `MAX_INPUT_TOKENS`를 넘으면 413, GPU 메모리가 부족하면 503.
- GPU가 하나라서 요청은 한 번에 하나씩 처리한다.

### `GET /health`

모델 상태와 GPU 메모리 사용량.

## 환경 변수

| 이름 | 기본값 |
|---|---|
| `MODEL_ID` | `Qwen/Qwen2.5-7B-Instruct-AWQ` |
| `DEVICE` | `cuda:0` |
| `MAX_INPUT_TOKENS` | `2048` |
| `CORS_ORIGINS` | `http://localhost:5173` (쉼표로 여러 개) |

---

# harness

틀린 문제 JSON으로 같은 포인트를 묻는 새 문제를 만든다. 위 서버를 먼저 띄워 둔다.

```bash
conda activate harness
cd llm
python -m harness run harness/examples/input.json   # 문제 생성 → runs/<시각>/
python -m harness quiz runs/<시각>/passed.json        # 풀기 → 다시 볼 문제가 next_input.json 으로
python -m harness run runs/<시각>/next_input.json     # 다음 사이클
python -m unittest                                   # 테스트
```

## 흐름

틀린 문제 하나마다

1. **분석** (LLM): 출제 포인트, 정답 이유, 내가 틀린 이유
2. 새 문제 3개를 하나씩 만든다. 각각 최대 3번 시도:
   1. **생성** (LLM): 같은 포인트. 노리는 것은 `result`에 따라 다르다 (아래 표)
   2. **코드 검사**: JSON, 빈칸 1개, 보기 A~D 4개와 중복 없음, 정답이 보기 안, 해설에 보기 기호 없음, 한자 섞임 없음, 원본·이미 만든 문제와 다른 문장
   3. **보기 섞기** (코드): 정답 자리 쏠림 방지
   4. **검증** (LLM, temperature 0): 정답을 모른 채 풀고, 답이 될 수 있는 보기를 모두 고름
   5. **코드 비교**: 고른 답이 정답과 같고, 답이 될 수 있는 보기가 정답 하나뿐인지
   - 실패하면 실패 이유만 다음 생성 프롬프트에 붙인다.

`result`에 따라 분석이 찾는 것(`gap`)과 생성이 노리는 것이 다르다. `solid`는 건너뛴다.

| `result` | 뜻 | 분석의 `gap` | 생성할 문제 |
|---|---|---|---|
| `wrong` | 틀림 | 왜 틀렸는지, 빠진 함정 | 같은 함정의 오답이 있는 문제 |
| `no_basis` | 맞혔지만 근거 없음 | 몰랐던 규칙 | 규칙을 알아야만 풀 수 있는 문제 |
| `weak_basis` | 맞혔지만 근거가 틀렸거나 부족함 | 풀이 방법이 왜 부족한지 | 그 방법으로만 풀면 틀리는 문제 |
| `solid` | 맞혔고 근거도 맞음 | — | 만들지 않음 |

## 입력

```json
[
  {
    "source": "TEST 2", "number": "112",
    "question": "Most picture ___ at Glowing Photo Lab go on sale at 3:00 P.M. today.",
    "choices": {"A": "framer", "B": "framing", "C": "framed", "D": "frames"},
    "correct_answer": "D", "my_answer": "C", "result": "wrong", "my_reason": "..."
  }
]
```

- `result`는 필수다. 빠지거나 답과 맞지 않으면 (틀렸는데 `wrong`이 아님, 맞혔는데 `wrong`) 입력 오류로 건너뛴다.
- `my_reason`에는 풀이 기록을 **원문 그대로** 붙여 넣는다. 해설을 보고 쓴 자기 진단이 섞여 있어도 된다. 분석 단계가 이것을 `point`와 `gap`으로 정리한다.
- `point`, `explanation`에는 해설지 원문을 넣는다. 프롬프트에는 넣지 않고 채점 기준으로만 쓴다.
- 다음 사이클 입력에는 `id`, `cycle`이 더 들어온다.
- 정답이 확실한 문제 묶음: `data/problems.json`

## 출력 (`runs/<시각>/`)

| 파일 | 내용 |
|---|---|
| `passed.json` | 통과한 문제. 입력과 같은 모양 + `id`, `parent_id`, `cycle`, `made_for`(원본의 `result`), `point`, `explanation`, `attempts` |
| `failed.json` | 3번 모두 실패한 문제와 시도별 이유 |
| `log.jsonl` | 단계별 프롬프트, 출력, 실패 이유, 토큰, 시간 (한 줄씩 바로 기록) |
| `summary.json` | 개수, 통과율, LLM 호출 수, 토큰, 시간 |
| `next_input.json` | `quiz`에서 다시 볼 문제 (다음 사이클 입력). 틀리면 `wrong`, 맞히면 근거를 물어 `solid`가 아닌 것만. 고른 이유는 해설을 보여 주기 전에 묻는다 |

id는 사이클마다 늘어난다: `TEST 2-112` → `TEST 2-112.1` → `TEST 2-112.1.3`. id만 보고 어느 원본에서 몇 번째 사이클로 나온 문제인지 안다.
