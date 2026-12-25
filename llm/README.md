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
