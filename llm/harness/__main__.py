"""실행: llm/ 에서

    python -m harness run harness/examples/input.json   # 문제 생성
    python -m harness quiz runs/<시각>/passed.json        # 풀고 틀린 문제를 다음 입력으로
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from harness.client import LocalAPIClient
from harness.pipeline import MAX_ATTEMPTS, VARIANTS, Pipeline
from harness.problem import load_problems
from harness.quiz import run_quiz
from harness.recorder import Recorder


def cmd_run(args) -> int:
    problems, invalid = load_problems(Path(args.input))
    for i, errors in invalid:
        print(f"입력 {i}번 건너뜀: {'; '.join(errors)}", file=sys.stderr)
    if not problems:
        print("처리할 문제가 없습니다.", file=sys.stderr)
        return 1

    llm = LocalAPIClient(args.api)
    run_dir = Path(args.out) / datetime.now().strftime("%Y%m%d-%H%M%S")
    rec = Recorder(run_dir)
    for i, errors in invalid:
        rec.log(stage="input", index=i, errors=errors)

    pipeline = Pipeline(llm, rec)
    try:
        for n, p in enumerate(problems, 1):
            print(f"[{n}/{len(problems)}] {p['id']}", flush=True)
            before = len(rec.passed)
            pipeline.run_problem(p)
            print(f"  통과 {len(rec.passed) - before}개", flush=True)
    finally:
        summary = rec.summary(
            input=str(args.input),
            model=llm.name,
            problems=len(problems),
            invalid_inputs=len(invalid),
            variants=VARIANTS,
            max_attempts=MAX_ATTEMPTS,
        )
        rec.close()

    print(f"\n결과: {run_dir}")
    print(
        f"생성 {summary['generated']}개, 실패 {summary['failed']}개, "
        f"LLM {summary['llm_calls']}회 / {summary['llm_seconds']}초 / "
        f"토큰 {summary['input_tokens']}+{summary['output_tokens']}"
    )
    return 0


def cmd_quiz(args) -> int:
    passed = Path(args.passed)
    run_quiz(passed, Path(args.out) if args.out else passed.with_name("next_input.json"))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="harness")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="틀린 문제 JSON으로 새 문제를 만든다")
    run.add_argument("input")
    run.add_argument("--out", default="runs", help="결과 폴더 (기본: runs)")
    run.add_argument("--api", default="http://localhost:8000", help="LLM 서버 주소")
    run.set_defaults(func=cmd_run)

    quiz = sub.add_parser("quiz", help="만든 문제를 풀고 틀린 문제를 다음 입력으로 저장한다")
    quiz.add_argument("passed", help="passed.json 경로")
    quiz.add_argument("--out", help="다음 입력 파일 (기본: 같은 폴더의 next_input.json)")
    quiz.set_defaults(func=cmd_quiz)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
