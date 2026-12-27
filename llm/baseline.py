"""모델 단독 기록: 하네스 없이 프롬프트 한 번으로 같은 일을 시킨다.

단계 나누기, 코드 검사, 재시도, 보기 섞기 없이 평범한 요청 하나만 보낸다.
하네스와 같은 정보(문제, 보기, 정답, 내 답, result, 풀이 기록)를 주고, 해설지(point, explanation)는 주지 않는다.

실행: llm/ 에서 python baseline.py data/problems.json [--repeat 5] [--tasks solve,organize] [--max-tokens 1500]
결과: runs/baseline-<시각>/log.jsonl (호출마다 한 줄)
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

from harness.client import LocalAPIClient
from harness.problem import load_problems

TEMPERATURE = 0.7  # 모델 기본값 (generation_config.json)
RESULT_KO = {
    "wrong": "틀림",
    "no_basis": "맞혔지만 근거 없음",
    "weak_basis": "맞혔지만 근거가 틀렸거나 부족함",
}


def show(p: dict) -> str:
    choices = "\n".join(f"({k}) {v}" for k, v in sorted(p["choices"].items()))
    return f"{p['question']}\n{choices}"


def student(p: dict) -> str:
    return (
        f"{show(p)}\n\n정답: ({p['correct_answer']})\n"
        f"학생의 답: ({p['my_answer']}) - {RESULT_KO[p['result']]}\n"
        f"학생의 풀이 기록:\n{p['my_reason']}"
    )


TASKS = {
    "solve": (
        400,
        lambda p: f"다음 토익 Part 5 문제를 풀어 줘. 정답 기호와 이유를 알려 줘.\n\n{show(p)}",
    ),
    "organize": (
        500,
        lambda p: "학생이 푼 토익 Part 5 문제와 풀이 기록이야. "
        "이 문제가 묻는 포인트와 학생에게 부족한 점을 정리해 줘.\n\n" + student(p),
    ),
    "generate": (
        1200,
        lambda p: "학생이 푼 토익 Part 5 문제와 풀이 기록이야. "
        "학생에게 다시 낼, 같은 포인트를 묻는 4지선다 문제 3개를 만들어 줘. "
        "빈칸은 하나씩이고, 각 문제에 정답과 해설을 달아 줘.\n\n" + student(p),
    ),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--out", default="runs")
    ap.add_argument("--api", default="http://localhost:8000")
    ap.add_argument("--tasks", default=",".join(TASKS), help="쉼표로 구분 (기본: 전부)")
    ap.add_argument("--max-tokens", type=int, help="모든 작업의 최대 출력 토큰 (기본: 작업별 값)")
    args = ap.parse_args()
    tasks = args.tasks.split(",")
    unknown = set(tasks) - set(TASKS)
    if unknown:
        raise SystemExit(f"모르는 작업: {unknown}")

    problems, invalid = load_problems(Path(args.input))
    if invalid:
        raise SystemExit(f"입력 오류: {invalid}")
    llm = LocalAPIClient(args.api)
    run_dir = Path(args.out) / f"baseline-{datetime.now():%Y%m%d-%H%M%S}"
    run_dir.mkdir(parents=True)

    with (run_dir / "log.jsonl").open("w", encoding="utf-8") as log:
        for task in tasks:
            default_tokens, make = TASKS[task]
            max_tokens = args.max_tokens or default_tokens
            for p in problems:
                prompt = make(p)
                for n in range(1, args.repeat + 1):
                    r = llm.ask("", prompt, max_new_tokens=max_tokens, temperature=TEMPERATURE)
                    log.write(json.dumps({
                        "task": task, "problem_id": p["id"], "run": n, "model": llm.name,
                        "temperature": TEMPERATURE, "max_new_tokens": max_tokens, "prompt": prompt, "output": r.text,
                        "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                        "elapsed_ms": r.elapsed_ms,
                    }, ensure_ascii=False) + "\n")
                    log.flush()
                    print(f"{task} {p['id']} #{n}: {r.output_tokens}토큰 {r.elapsed_ms / 1000:.1f}초", flush=True)
    print(f"결과: {run_dir}")


if __name__ == "__main__":
    main()
