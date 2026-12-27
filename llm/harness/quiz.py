"""생성한 문제를 터미널에서 풀고, 다시 볼 문제를 다음 사이클 입력으로 저장한다.

틀린 문제는 result=wrong, 맞혔어도 근거가 없거나 부족했던 문제는 no_basis / weak_basis로 넘긴다.
"""

import json
from pathlib import Path

from harness.checks import LETTERS

# 다음 사이클 입력에 넘길 필드 (입력 형식 + 계보).
CARRY = ("id", "source", "number", "cycle", "question", "choices", "correct_answer", "point")

BASIS = {"1": "solid", "2": "weak_basis", "3": "no_basis"}


def _ask(prompt: str, valid) -> str:
    answer = ""
    while answer not in valid:
        answer = input(prompt).strip().upper()
    return answer


def run_quiz(passed_path: Path, out_path: Path) -> None:
    questions = json.loads(passed_path.read_text(encoding="utf-8"))
    if not questions:
        print("풀 문제가 없습니다.")
        return

    again, counts = [], {r: 0 for r in ("wrong", "no_basis", "weak_basis", "solid")}
    for i, q in enumerate(questions, 1):
        print(f"\n[{i}/{len(questions)}] {q['question']}")
        for k in LETTERS:
            print(f"  ({k}) {q['choices'][k]}")
        answer = _ask("답 (A-D): ", LETTERS)
        # 해설을 보기 전에 물어야 풀 때 한 생각이 남는다.
        reason = input("왜 골랐나요? (Enter로 건너뛰기): ").strip()

        correct = q["correct_answer"]
        if answer == correct:
            print("맞았습니다.")
            result = BASIS[_ask("근거는? 1 확실 / 2 부족 / 3 없음: ", BASIS)]
        else:
            print(f"틀렸습니다. 정답은 ({correct}) {q['choices'][correct]}")
            result = "wrong"
        print(f"해설: {q['explanation']}")
        counts[result] += 1
        if result == "solid":
            continue
        again.append({**{k: q[k] for k in CARRY}, "my_answer": answer, "result": result, "my_reason": reason})

    print(
        f"\n{len(questions)}문제: 틀림 {counts['wrong']}, 근거 없음 {counts['no_basis']}, "
        f"근거 부족 {counts['weak_basis']}, 확실 {counts['solid']}"
    )
    if again:
        out_path.write_text(json.dumps(again, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"다시 볼 {len(again)}문제를 다음 사이클 입력으로 저장했습니다: {out_path}")
