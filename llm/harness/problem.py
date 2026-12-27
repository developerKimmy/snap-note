"""입력 문제 읽기.

입력은 아래 모양의 객체를 담은 JSON 배열이다 (객체 하나만 있어도 된다).

    {
      "source": "TEST 2", "number": "112",
      "question": "Most picture ___ at ...",
      "choices": {"A": "framer", "B": "framing", "C": "framed", "D": "frames"},
      "correct_answer": "D", "my_answer": "C", "my_reason": "..."
    }

하네스가 만든 문제를 풀고 다시 넣을 때는 `id`, `cycle`, `point`가 함께 들어온다.
"""

import json
from pathlib import Path

from harness.checks import check_input


def problem_id(p: dict) -> str:
    return p.get("id") or f"{p['source']}-{p['number']}"


def load_problems(path: Path) -> tuple[list[dict], list[tuple[int, list[str]]]]:
    """(형식이 맞는 문제, [(배열 위치, 오류 목록)])를 돌려준다."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise ValueError("입력은 문제 객체의 배열이어야 합니다.")

    problems, invalid, seen = [], [], set()
    for i, p in enumerate(data):
        errors = check_input(p)
        if not errors:
            p = {**p, "number": str(p["number"])}
            pid = problem_id(p)
            if pid in seen:
                errors = [f"id가 겹칩니다: {pid}"]
            else:
                seen.add(pid)
                problems.append({**p, "id": pid, "cycle": int(p.get("cycle", 0))})
        if errors:
            invalid.append((i, errors))
    return problems, invalid
