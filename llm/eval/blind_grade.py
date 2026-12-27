"""가리고 채점하기 (채점 기준 6장).

make:    채점용 파일(조건 이름 없음, 순서 섞음)과 연결 파일을 만든다.
         채점자에게 주는 것은 grader_prompt.md 하나뿐이다.
         key.json(번호 ↔ 원래 출력)은 채점자에게 주지 않는다.
collect: 두 채점자의 결과를 번호에서 원래 출력으로 되돌리고, 판정을 비교한다.

실행 (llm/ 에서):
  python eval/blind_grade.py make  --out eval/blind-1
  python eval/blind_grade.py collect --out eval/blind-1
"""

import argparse
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CRITERIA = ROOT / "docs" / "grading-criteria.md"
PROBLEMS = ROOT / "llm" / "data" / "problems.json"
RUNS = {  # 작업별로 쓰는 실행 (채점 기준 7장 "잘린 출력")
    "solve": ROOT / "llm" / "runs" / "baseline-20261227-091101" / "log.jsonl",
    "organize": ROOT / "llm" / "runs" / "baseline-20261227-091101" / "log.jsonl",
    "generate": ROOT / "llm" / "runs" / "baseline-20261226-135037" / "log.jsonl",
}
TASK_KO = {"solve": "문제 풀기", "organize": "풀이 기록 정리", "generate": "문제 만들기"}
RESULT_KO = {"wrong": "틀림", "no_basis": "맞혔지만 근거 없음", "weak_basis": "맞혔지만 근거가 틀렸거나 부족함"}
VERDICTS = ["usable", "fix_explanation", "fail_q1", "fail_q2", "fail_q3", "hold"]
SEED = 20261227


def criteria_for_grader() -> str:
    """1~4장만, "(사례 n)" 표시를 지워서 준다."""
    text = CRITERIA.read_text(encoding="utf-8")
    start = text.index("## 1. 문제 만들기")
    end = text.index("## 5. 사용하는 순서")
    body = text[start:end].rstrip().rstrip("-").rstrip()
    body = re.sub(r"\s*\*\*\(사례 \d+\)\*\*", "", body)
    return body


def show(p: dict) -> str:
    choices = "\n".join(f"({k}) {v}" for k, v in sorted(p["choices"].items()))
    return f"{p['question']}\n{choices}"


def given(task: str, p: dict) -> str:
    """모델에게 실제로 준 문제 데이터 (지시문 제외). llm/baseline.py 와 같아야 한다."""
    if task == "solve":
        return show(p)
    return (
        f"{show(p)}\n\n정답: ({p['correct_answer']})\n"
        f"학생의 답: ({p['my_answer']}) - {RESULT_KO[p['result']]}\n"
        f"학생의 풀이 기록:\n{p['my_reason']}"
    )


def original(p: dict) -> str:
    return f"{show(p)}\n정답: ({p['correct_answer']}) {p['choices'][p['correct_answer']]}"


FORMAT = """## 답하는 형식

모든 항목을 채점한 뒤, 아래 형식의 JSON 배열 하나만 ```json 코드 블록에 넣어 답한다. 다른 말은 쓰지 않는다.

- 문제 풀기: {"id": "...", "pass": true/false, "reason": "..."}
- 풀이 기록 정리: {"id": "...", "q1": true/false, "q2": true/false, "truncated": true/false, "reason": "..."}
- 문제 만들기: {"id": "...", "questions": [{"n": 1, "question": "모델이 만든 문제 문장", "verdict": "...", "hold_on": null, "reason": "..."}], "bundle": true/false, "bundle_reason": "..."}

문제 만들기의 verdict는 다음 중 하나다.
- usable: 쓸 수 있음
- fix_explanation: 해설 고치면 쓸 수 있음
- fail_q1 / fail_q2 / fail_q3: 질문 1 / 2 / 3에서 탈락
- hold: 보류. hold_on에 막힌 질문 번호(1~4)를 적는다

모델이 만든 문제가 3개가 아니면 있는 만큼만 적고 reason에 그 사실을 적는다. "아니요"(false, 탈락, 보류)에는 reason에 이유를 한 줄 적는다. "예"면 reason은 빈 문자열로 둔다.
"""


def make(out: Path) -> None:
    problems = {f"{p['source']}-{p['number']}": p for p in json.loads(PROBLEMS.read_text(encoding="utf-8"))}
    items = []
    for task, path in RUNS.items():
        for line in path.open(encoding="utf-8"):
            r = json.loads(line)
            if r["task"] == task:
                items.append({"task": task, "problem_id": r["problem_id"], "run": r["run"],
                              "log": str(path.relative_to(ROOT)), "output": r["output"]})
    random.Random(SEED).shuffle(items)  # 출력 하나가 묶음 하나라 묶음은 흩어지지 않는다
    key, blocks = [], []
    for i, it in enumerate(items, 1):
        gid = f"G{i:02d}"
        p = problems[it["problem_id"]]
        key.append({"id": gid, **{k: it[k] for k in ("task", "problem_id", "run", "log")}})
        blocks.append(
            f"### {gid} · {TASK_KO[it['task']]}\n\n"
            f"**원본 문제**\n\n~~~~text\n{original(p)}\n~~~~\n\n"
            f"**모델에게 준 문제 데이터**\n\n~~~~text\n{given(it['task'], p)}\n~~~~\n\n"
            f"**모델의 출력**\n\n~~~~text\n{it['output']}\n~~~~\n"
        )
    prompt = (
        "아래 채점 기준으로 항목을 하나씩 채점한다. \"아니요\"에는 이유를 한 줄 적는다.\n\n"
        "# 채점 기준\n\n" + criteria_for_grader() + "\n\n" + FORMAT
        + f"\n# 채점할 항목 ({len(items)}개)\n\n" + "\n".join(blocks)
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "grader_prompt.md").write_text(prompt, encoding="utf-8")
    (out / "key.json").write_text(json.dumps({"seed": SEED, "items": key}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{out / 'grader_prompt.md'}: 항목 {len(items)}개, {len(prompt)}자")


def parse_result(path: Path) -> tuple[list, dict]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    text = raw["result"]
    m = re.search(r"```json\s*(.*?)```", text, re.S)
    data = json.loads(m.group(1) if m else text)
    return data, {"models": sorted(raw.get("modelUsage", {})), "cost_usd": raw.get("total_cost_usd")}


def lane(v: str) -> str:
    return {"usable": "쓴다", "fix_explanation": "해설을 고쳐서 쓴다", "hold": "보류"}.get(v, "버린다")


def collect(out: Path) -> None:
    key = {k["id"]: k for k in json.loads((out / "key.json").read_text(encoding="utf-8"))["items"]}
    graders = {}
    for name in ("A", "B"):
        data, meta = parse_result(out / f"grader-{name}.raw.json")
        graders[name] = ({d["id"]: d for d in data}, meta)
    missing = {n: sorted(set(key) - set(g)) for n, (g, _) in graders.items()}
    rows = []
    for gid, k in sorted(key.items(), key=lambda kv: (kv[1]["task"], kv[1]["problem_id"], kv[1]["run"])):
        a, b = graders["A"][0].get(gid), graders["B"][0].get(gid)
        rows.append({"id": gid, **k, "A": a, "B": b})
    json.dump({"graders": {n: m for n, (_, m) in graders.items()}, "missing": missing, "rows": rows},
              (out / "merged.json").open("w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({"graders": {n: m for n, (_, m) in graders.items()}, "missing": missing}, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["make", "collect"])
    ap.add_argument("--out", type=Path, default=Path("eval/blind-1"))
    a = ap.parse_args()
    {"make": make, "collect": collect}[a.cmd](a.out)
