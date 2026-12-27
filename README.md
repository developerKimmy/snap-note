# snap-note

자격증 공부하면서 틀린 문제와 단어, 외울 문장을 반복 복습하기 위한 암기 앱. (개발 중)

## 구조

- `ui/` — 웹 앱 (React + Vite + TypeScript)
- `llm/` — 로컬 LLM에 질문하는 API (FastAPI)
- `docs/` — 문서

## 실행

```bash
cd ui
pnpm install   # 처음 한 번
pnpm dev       # 개발 서버
pnpm build     # 배포용 빌드
pnpm lint      # 코드 검사
pnpm test      # 테스트
```

## 문서

- [전체 흐름](docs/overview.md)
- [기획](docs/planning.md)
- [구조](docs/architecture.md)
- [가져오기 JSON 형식](docs/import-json.md)
- [세부 사항 메모](docs/details.md)
- [하네스 검증 결과 (1차)](docs/harness-verify-1.md)
- [채점 기준](docs/grading-criteria.md)
- [모델 단독 기록 (1차)](docs/model-baseline.md) · [출력 원문과 항목별 판정](docs/model-baseline-items.md)
- [모델 단독 기록 다시 채점 (1차)](docs/model-baseline-regrade-1.md)
