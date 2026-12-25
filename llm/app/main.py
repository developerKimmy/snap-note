"""로컬 LLM에 질문하는 API.

실행: llm/ 에서 `conda activate harness` 후 `uvicorn app.main:app --port 8000`
"""

import os
from contextlib import asynccontextmanager

import torch
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.model import InputTooLongError, LocalLLM

MODEL_ID = os.getenv("MODEL_ID", "Qwen/Qwen2.5-7B-Instruct-AWQ")
DEVICE = os.getenv("DEVICE", "cuda:0")
MAX_INPUT_TOKENS = int(os.getenv("MAX_INPUT_TOKENS", "2048"))
# ui 개발 서버(Vite 기본 포트)에서 부를 수 있게 허용한다. 쉼표로 여러 개.
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

llm: LocalLLM | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global llm
    # 모델은 서버가 뜰 때 한 번만 올린다 (10초 남짓 걸림).
    llm = LocalLLM(MODEL_ID, DEVICE, MAX_INPUT_TOKENS)
    yield
    llm = None
    torch.cuda.empty_cache()


app = FastAPI(title="snap-note LLM", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, description="질문")
    system: str | None = Field(None, description="시스템 프롬프트 (선택)")
    max_new_tokens: int = Field(512, ge=1, le=2048, description="답변 최대 토큰 수")
    temperature: float = Field(0.7, ge=0, le=2, description="0이면 항상 같은 답")


class AskResponse(BaseModel):
    answer: str
    model: str
    input_tokens: int
    output_tokens: int
    elapsed_ms: int


@app.get("/health")
def health():
    return {
        "status": "ok" if llm else "loading",
        "model": MODEL_ID,
        "gpu_memory_gb": round(torch.cuda.memory_allocated() / 2**30, 2),
    }


# async가 아닌 def라서 FastAPI가 별도 스레드에서 돌린다 (생성 중에도 /health는 응답).
@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    if llm is None:
        raise HTTPException(503, "모델을 아직 올리는 중입니다.")
    try:
        result = llm.ask(req.question, req.system, req.max_new_tokens, req.temperature)
    except InputTooLongError as e:
        raise HTTPException(413, str(e))
    except torch.cuda.OutOfMemoryError:
        raise HTTPException(503, "GPU 메모리가 부족합니다. 질문이나 max_new_tokens를 줄여 주세요.")
    return AskResponse(
        answer=result.text,
        model=MODEL_ID,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        elapsed_ms=result.elapsed_ms,
    )
