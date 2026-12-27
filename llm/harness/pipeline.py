"""틀린 문제 하나로 새 문제를 만드는 루프.

분석(1번) → 문제마다 [생성 → 코드 검사 → 보기 섞기 → 정답 모르고 풀기 → 코드로 비교]
실패하면 이유를 붙여 다시 생성하고, MAX_ATTEMPTS번 실패하면 그 문제는 포기한다.
"""

import random

from harness import prompts
from harness.checks import (
    ANALYSIS_KEYS,
    LETTERS,
    check_analysis,
    check_generated,
    check_verify,
    parse_json,
)
from harness.client import LLMClient
from harness.recorder import Recorder

MAX_ATTEMPTS = 3
VARIANTS = 3

# 단계별 생성 설정. 검증은 매번 같은 결과가 나오게 temperature 0.
SETTINGS = {
    "analyze": {"max_new_tokens": 400, "temperature": 0.3},
    "generate": {"max_new_tokens": 500, "temperature": 0.8},
    "verify": {"max_new_tokens": 500, "temperature": 0.0},
}


class Pipeline:
    def __init__(self, llm: LLMClient, rec: Recorder, rng: random.Random | None = None):
        self.llm = llm
        self.rec = rec
        self.rng = rng or random.Random()

    def _call(self, stage: str, system: str, user: str, ctx: dict) -> tuple[dict | None, list[str]]:
        """LLM을 한 번 부르고 JSON으로 읽는다. (결과, 오류 목록)."""
        reply = self.llm.ask(system, user, **SETTINGS[stage])
        try:
            data, errors = parse_json(reply.text), []
        except ValueError as e:
            data, errors = None, [f"JSON으로 읽을 수 없습니다: {e}"]
        self.rec.log(
            **ctx,
            stage=stage,
            input={"system": system, "user": user},
            output=reply.text,
            input_tokens=reply.input_tokens,
            output_tokens=reply.output_tokens,
            elapsed_ms=reply.elapsed_ms,
            errors=errors,
        )
        return data, errors

    def _check(self, stage: str, errors: list[str], ctx: dict):
        """LLM 호출 없이 한 코드 검사 결과를 남긴다."""
        self.rec.log(**ctx, stage=stage, ok=not errors, errors=errors)

    def _shuffle(self, q: dict) -> dict:
        # 작은 모델은 정답을 원본과 같은 자리에 두는 버릇이 있어서 코드로 섞는다.
        words = [q["choices"][k] for k in LETTERS]
        answer_word = q["choices"][q["correct_answer"]]
        self.rng.shuffle(words)
        choices = dict(zip(LETTERS, words))
        correct = next(k for k, v in choices.items() if v == answer_word)
        return {**q, "choices": choices, "correct_answer": correct}

    def analyze(self, p: dict) -> tuple[dict | None, list[str]]:
        feedback: list[str] = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            ctx = {"problem_id": p["id"], "attempt": attempt}
            data, errors = self._call("analyze", *prompts.analyze(p, feedback), ctx)
            if data is not None:
                errors = check_analysis(data)
                self._check("check_analysis", errors, ctx)
            if not errors:
                return {k: data[k] for k in ANALYSIS_KEYS}, []
            feedback = errors
        return None, feedback

    def make_variant(
        self, p: dict, analysis: dict, variant: int, existing: list[str]
    ) -> tuple[dict | None, list[dict]]:
        """(통과한 문제, 시도별 실패 기록)."""
        failures: list[dict] = []
        feedback: list[str] = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            ctx = {"problem_id": p["id"], "variant": variant, "attempt": attempt}
            stage = "generate"
            g, errors = self._call("generate", *prompts.generate(p, analysis, existing, feedback), ctx)
            if g is not None:
                stage = "check_generated"
                errors = check_generated(g, existing)
                self._check(stage, errors, ctx)
            if not errors:
                g = self._shuffle(g)
                stage = "verify"
                v, errors = self._call("verify", *prompts.verify(g), ctx)
                if v is not None:
                    stage = "check_verify"
                    errors = check_verify(v, g["correct_answer"])
                    self._check(stage, errors, ctx)
            if not errors:
                return g, failures
            failures.append({"attempt": attempt, "stage": stage, "errors": errors, "output": g})
            feedback = errors
        return None, failures

    def run_problem(self, p: dict) -> None:
        if p["result"] == "solid":
            self.rec.log(problem_id=p["id"], stage="skip", errors=["근거까지 맞힌 문제라 건너뜁니다."])
            return

        base = {
            "parent_id": p["id"],
            "source": p["source"],
            "number": p["number"],
            "cycle": p["cycle"] + 1,
            "made_for": p["result"],
        }
        analysis, errors = self.analyze(p)
        if analysis is None:
            for v in range(1, VARIANTS + 1):
                self.rec.add_failed(
                    {"id": f"{p['id']}.{v}", **base, "stage": "analyze", "attempts": [{"errors": errors}]}
                )
            return

        existing = [p["question"]]
        for v in range(1, VARIANTS + 1):
            q, failures = self.make_variant(p, analysis, v, existing)
            item_id = f"{p['id']}.{v}"
            if q is None:
                self.rec.add_failed({"id": item_id, **base, "point": analysis["point"], "attempts": failures})
                continue
            existing.append(q["question"])
            self.rec.add_passed(
                {
                    "id": item_id,
                    **base,
                    "question": q["question"],
                    "choices": q["choices"],
                    "correct_answer": q["correct_answer"],
                    "point": analysis["point"],
                    "explanation": q["explanation"],
                    "attempts": len(failures) + 1,
                }
            )
