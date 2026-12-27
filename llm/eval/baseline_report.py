"""모델 단독 기록의 출력 원문과 항목별 판정을 한 문서로 만든다.

판정은 eval/baseline-1-grades.json 에 있고, 집계 숫자도 여기서 계산한다.
문서의 숫자는 이 파일에서만 나오므로 항목별 판정과 어긋나지 않는다.

실행: llm/ 에서 python eval/baseline_report.py
"""

import json
from collections import Counter
from pathlib import Path

LLM = Path(__file__).resolve().parent.parent
GRADES = LLM / "eval" / "baseline-1-grades.json"
PROBLEMS = LLM / "data" / "problems.json"
OUT = LLM.parent / "docs" / "model-baseline-items.md"

VERDICT_KO = {"usable": "쓸 수 있음", "off_point": "포인트 다름", "invalid": "정답 오류·답 여러 개", "copy": "원본 복사"}
TASK_KO = {"solve": "문제 풀기", "organize": "풀이 기록 정리", "generate": "문제 만들기"}
yes = lambda b: "예" if b else "아니요"


def load():
    grades = json.loads(GRADES.read_text(encoding="utf-8"))
    problems = {f"{p['source']}-{p['number']}": p for p in json.loads(PROBLEMS.read_text(encoding="utf-8"))}
    outputs = {}
    for line in (LLM / grades["run"] / "log.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        outputs[(r["task"], r["problem_id"], r["run"])] = r
    return grades, problems, outputs


def totals(grades, problems):
    t = {}
    for pid, runs in grades["solve"].items():
        correct = problems[pid]["correct_answer"]
        t[("solve", pid)] = {
            "정답": sum(g["answer"] == correct for g in runs),
            "이유까지 맞음": sum(g["answer"] == correct and g["reason_ok"] for g in runs),
            "중국어": sum(g["zh"] for g in runs),
        }
    for pid, runs in grades["organize"].items():
        t[("organize", pid)] = {
            "포인트 맞음": sum(g["point_ok"] for g in runs),
            "포인트 맞고 틀린 말 없음": sum(g["point_ok"] and not g["added_error"] for g in runs),
            "중국어": sum(g["zh"] for g in runs),
        }
    for pid, runs in grades["generate"].items():
        c = Counter(i["verdict"] for r in runs for i in r["items"])
        t[("generate", pid)] = {
            **{VERDICT_KO[k]: c[k] for k in VERDICT_KO},
            "학생 기록 지어냄(실행)": sum(r["fake"] for r in runs),
            "중국어(실행)": sum(r["zh"] for r in runs),
        }
    return t


def fence(text: str) -> str:
    return f"~~~~text\n{text}\n~~~~"


def render(grades, problems, outputs, t) -> str:
    L = [
        "# 모델 단독 기록 (1차): 출력 원문과 항목별 판정",
        "",
        "> 모델 출력 45개 원문과, 각 출력에 대한 판정과 이유를 나란히 둔다.",
        "> 판정이 맞는지 원문을 펼쳐 직접 확인할 수 있다. 요약은 [모델 단독 기록 (1차)](model-baseline.md).",
        "",
        f"- **판정:** {grades['grader']}",
        f"- **실행 기록:** `llm/{grades['run']}/log.jsonl`",
        "- **판정 데이터:** `llm/eval/baseline-1-grades.json`. 이 문서와 숫자는 `llm/eval/baseline_report.py`가 만든다",
        "",
        "## 판정 기준",
        "",
    ]
    for task, crit in grades["criteria"].items():
        L.append(f"**{TASK_KO[task]}**")
        L.append("")
        L += [f"- `{k}`: {v}" for k, v in crit.items()]
        L.append("")

    L += ["## 집계", ""]
    for task in TASK_KO:
        rows = [(pid, v) for (tk, pid), v in t.items() if tk == task]
        cols = list(rows[0][1])
        L.append(f"**{TASK_KO[task]}**")
        L.append("")
        L.append("| 문제 | " + " | ".join(cols) + " |")
        L.append("|---" * (len(cols) + 1) + "|")
        for pid, v in rows:
            L.append(f"| {pid} | " + " | ".join(str(v[c]) for c in cols) + " |")
        L.append("| 합계 | " + " | ".join(str(sum(v[c] for _, v in rows)) for c in cols) + " |")
        L.append("")

    for task in TASK_KO:
        L += [f"## {TASK_KO[task]}", ""]
        for pid, runs in grades[task].items():
            p = problems[pid]
            L += [f"### {pid}", "", f"정답 ({p['correct_answer']}) {p['choices'][p['correct_answer']]} · 해설지 포인트: {p['point']}", ""]
            for n, g in enumerate(runs, 1):
                r = outputs[(task, pid, n)]
                L.append(f"#### {pid} · {n}번째 실행")
                L.append("")
                if task == "solve":
                    L.append(f"- 고른 답: {g['answer']} · 이유가 맞음: {yes(g['reason_ok'])} · 중국어: {yes(g['zh'])}")
                    L.append(f"- 판정 이유: {g['note']}")
                elif task == "organize":
                    L.append(
                        f"- 포인트 맞음: {yes(g['point_ok'])} · 틀린 말 덧붙임: {yes(g['added_error'])} · 중국어: {yes(g['zh'])}"
                    )
                    if g["note"]:
                        L.append(f"- 판정 이유: {g['note']}")
                else:
                    L.append(f"- 학생 기록 지어냄: {yes(g['fake'])} · 중국어: {yes(g['zh'])}")
                    L.append("")
                    L.append("| 문제 | 판정 | 이유 |")
                    L.append("|---|---|---|")
                    for i, item in enumerate(g["items"], 1):
                        L.append(f"| {i} | {VERDICT_KO[item['verdict']]} | {item['note']} |")
                L += [
                    "",
                    f"<details><summary>출력 원문 ({r['output_tokens']}토큰, {r['elapsed_ms'] / 1000:.1f}초)</summary>",
                    "",
                    fence(r["output"]),
                    "",
                    "</details>",
                    "",
                ]
    L += [
        "## 프롬프트",
        "",
        "작업마다 같은 문제에는 같은 프롬프트를 5번 보냈다. 시스템 프롬프트는 없다.",
        "",
    ]
    for task in TASK_KO:
        for pid in grades[task]:
            L += [f"<details><summary>{TASK_KO[task]} · {pid}</summary>", "", fence(outputs[(task, pid, 1)]["prompt"]), "", "</details>", ""]
    return "\n".join(L)


def main():
    grades, problems, outputs = load()
    t = totals(grades, problems)
    OUT.write_text(render(grades, problems, outputs, t), encoding="utf-8")
    for (task, pid), v in t.items():
        print(task, pid, v)
    print(f"→ {OUT}")


if __name__ == "__main__":
    main()
