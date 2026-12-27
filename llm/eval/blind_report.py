"""두 채점자의 결과(merged.json)를 채점 기준 6장대로 비교해 문서로 만든다.

실행 (llm/ 에서): python eval/blind_report.py --out eval/blind-1 --doc ../docs/model-baseline-regrade-1.md
채점자 이름(A, B)과 모델의 연결(graders-key.json)은 문서에 쓰지 않는다.
"""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

LANE = {"usable": "쓴다", "fix_explanation": "해설을 고쳐서 쓴다", "hold": "보류"}
VERDICT_KO = {"usable": "쓸 수 있음", "fix_explanation": "해설 고치면 쓸 수 있음", "fail_q1": "질문 1에서 탈락",
              "fail_q2": "질문 2에서 탈락", "fail_q3": "질문 3에서 탈락", "hold": "보류"}
OLD = {"usable": "쓴다", "invalid": "버린다 (질문 1)", "off_point": "버린다 (질문 2)", "copy": "버린다 (질문 3)"}
TASK_KO = {"solve": "문제 풀기", "organize": "풀이 기록 정리", "generate": "문제 만들기"}
SEED = 20261227


def lane(v):
    return LANE.get(v, "버린다")


def org_pass(x):
    return x["q1"] and x["q2"]


def main(out: Path, doc: Path) -> None:
    m = json.loads((out / "merged.json").read_text(encoding="utf-8"))
    rows = m["rows"]
    outputs = {}
    for r in rows:
        for line in (Path(__file__).resolve().parents[2] / r["log"]).open(encoding="utf-8"):
            x = json.loads(line)
            if (x["task"], x["problem_id"], x["run"]) == (r["task"], r["problem_id"], r["run"]):
                outputs[r["id"]] = x["output"]
    old = json.loads((out.parent / "baseline-1-grades.json").read_text(encoding="utf-8"))["generate"]
    rnd = random.Random(SEED)

    split, hold, both_pass, solve_org_pass = [], [], [], {"solve": [], "organize": []}
    counts = {"A": Counter(), "B": Counter()}
    agreed = Counter()
    bundle = Counter()
    task_tally = {t: Counter() for t in ("solve", "organize")}
    changes = []
    for r in rows:
        a, b = r["A"], r["B"]
        if r["task"] == "generate":
            for qa, qb in zip(a["questions"], b["questions"]):
                counts["A"][qa["verdict"]] += 1
                counts["B"][qb["verdict"]] += 1
                item = {"row": r, "n": qa["n"], "qa": qa, "qb": qb}
                if "hold" in (qa["verdict"], qb["verdict"]):
                    hold.append(item)
                elif lane(qa["verdict"]) != lane(qb["verdict"]):
                    split.append(item)
                else:
                    l = lane(qa["verdict"])
                    if l == "버린다" and qa["verdict"] != qb["verdict"]:
                        agreed["버린다 (질문 번호 갈림)"] += 1
                    elif l == "버린다":
                        agreed[VERDICT_KO[qa["verdict"]]] += 1
                    else:
                        agreed[VERDICT_KO[qa["verdict"]]] += 1
                        both_pass.append(item)
                o = old[r["problem_id"]][r["run"] - 1]["items"][qa["n"] - 1]
                new = lane(qa["verdict"]) if lane(qa["verdict"]) == lane(qb["verdict"]) else "갈림"
                if new == "버린다":
                    new = f"버린다 (질문 {qa['verdict'][-1]})" if qa["verdict"] == qb["verdict"] else "버린다 (질문 번호 갈림)"
                changes.append((r, qa["n"], OLD[o["verdict"]], new, o["note"]))
            bundle["같음" if a["bundle"] == b["bundle"] else "갈림"] += 1
            if a["bundle"] == b["bundle"]:
                bundle["예" if a["bundle"] else "아니요"] += 1
        else:
            pa, pb = (a["pass"], b["pass"]) if r["task"] == "solve" else (org_pass(a), org_pass(b))
            if pa != pb:
                split.append({"row": r, "n": None, "qa": a, "qb": b})
                task_tally[r["task"]]["갈림"] += 1
            else:
                task_tally[r["task"]]["둘 다 통과" if pa else "둘 다 탈락"] += 1
                if pa:
                    solve_org_pass[r["task"]].append(r)

    sample = both_pass if len(both_pass) <= 5 else rnd.sample(both_pass, 5)
    so_sample = {t: (v if len(v) <= 2 else rnd.sample(v, 2)) for t, v in solve_org_pass.items()}

    def reasons(qa, qb):
        pair = [qa.get("reason", ""), qb.get("reason", "")]
        rnd.shuffle(pair)  # 어느 채점자의 이유인지 가린다
        return pair

    L = []
    w = L.append
    w("# 모델 단독 기록 다시 채점 (1차)\n")
    w("> 이 문서는 `llm/eval/blind_report.py`가 `llm/eval/blind-1/merged.json`에서 만든다. 직접 고치지 않는다.\n")
    w("- **기준:** [채점 기준 v0.7](grading-criteria.md)")
    w("- **채점한 것:** 모델 단독 기록(①)의 출력 45개. 문제 풀기와 기록 정리는 `llm/runs/baseline-20261227-091101/`, 문제 만들기는 `llm/runs/baseline-20261226-135037/`")
    w("- **채점자:** 두 Claude 모델이 각자 빈 폴더에서, 도구를 모두 끈 채 채점용 파일 하나만 보고 채점했다. 이 문서에서는 어느 모델의 판정인지 가린다. 연결은 `llm/eval/blind-1/graders-key.json`에 있다.")
    cost = sum(g["cost_usd"] or 0 for g in m["graders"].values())
    w(f"- **채점 비용:** 두 채점자 합계 약 ${cost:.2f}\n")

    w("## 수인 님이 볼 것\n")
    w(f"| 구분 | 개수 |\n|---|---|\n| 판정이 갈림 | {len(split)} |\n| 보류 | {len(hold)} |\n"
      f"| 문제 만들기: 둘 다 통과시킨 것 중 확인 | {len(sample)} (전체 {len(both_pass)}) |\n"
      f"| 문제 풀기: 둘 다 통과시킨 것 중 확인 | {len(so_sample['solve'])} (전체 {len(solve_org_pass['solve'])}) |\n"
      f"| 풀이 기록 정리: 둘 다 통과시킨 것 중 확인 | {len(so_sample['organize'])} (전체 {len(solve_org_pass['organize'])}) |\n")

    def show_output(r):
        w(f"<details><summary>모델의 출력 원문 ({r['id']})</summary>\n\n~~~~text\n{outputs[r['id']]}\n~~~~\n</details>\n")

    def label(r, n):
        s = f"{r['id']} · {TASK_KO[r['task']]} · 원본 {r['problem_id']} · {r['run']}번째 실행"
        return s + (f" · {n}번째 문제" if n else "")

    if split:
        w("### 판정이 갈린 것\n")
        for it in split:
            r = it["row"]
            w(f"#### {label(r, it['n'])}\n")
            if it["n"]:
                w(f"- 문제: {it['qa']['question']}")
                va, vb = VERDICT_KO[it["qa"]["verdict"]], VERDICT_KO[it["qb"]["verdict"]]
                w(f"- 두 판정: {' / '.join(sorted([va, vb]))}")
            for i, reason in enumerate(reasons(it["qa"], it["qb"]), 1):
                w(f"- 이유 {i}: {reason or '(예라서 이유 없음)'}")
            w("- **수인 님 판정:** \n")
            show_output(r)
    if hold:
        w("### 보류\n")
        for it in hold:
            r = it["row"]
            w(f"#### {label(r, it['n'])}\n")
            w(f"- 문제: {it['qa']['question']}")
            for i, reason in enumerate(reasons(it["qa"], it["qb"]), 1):
                w(f"- 이유 {i}: {reason or '(이유 없음)'}")
            w("- **수인 님 판정:** \n")
            show_output(r)
    if sample:
        w("### 둘 다 통과시킨 문제 (확인용)\n")
        w("두 채점자가 똑같이 놓친 것이 있는지 본다. 버려야 할 문제가 하나라도 있으면 다른 회사 모델을 채점자로 추가한다(6장).\n")
        for it in sample:
            r = it["row"]
            w(f"#### {label(r, it['n'])}\n")
            w(f"- 문제: {it['qa']['question']}")
            w(f"- 두 판정: {VERDICT_KO[it['qa']['verdict']]} / {VERDICT_KO[it['qb']['verdict']]}")
            w("- **수인 님 판정:** \n")
        for r in {id(it["row"]): it["row"] for it in sample}.values():
            show_output(r)
    for t, v in so_sample.items():
        if v:
            w(f"### {TASK_KO[t]}: 둘 다 통과시킨 것 (확인용)\n")
            for r in v:
                w(f"#### {label(r, None)}\n\n- **수인 님 판정:** \n")
                show_output(r)

    w("## 집계\n")
    w("### 문제 만들기 (만든 문제 45개)\n")
    w("두 채점자의 판정이 같은 갈래인 것만 센다. 갈린 것과 보류는 수인 님이 정할 때까지 따로 둔다.\n")
    w("| 판정 | 개수 |\n|---|---|")
    for k in ["쓸 수 있음", "해설 고치면 쓸 수 있음", "질문 1에서 탈락", "질문 2에서 탈락", "질문 3에서 탈락", "버린다 (질문 번호 갈림)"]:
        w(f"| {k} | {agreed[k]} |")
    w(f"| 갈림 (수인 님 결정 대기) | {sum(1 for s in split if s['n'])} |\n| 보류 | {len(hold)} |\n")
    w("채점자별로 센 것:\n")
    w("| 판정 | 채점자 가 | 채점자 나 |\n|---|---|---|")
    ga, gb = counts["A"], counts["B"]  # 가 = A, 나 = B. 어느 모델인지는 graders-key.json 에만 있다
    for v in ["usable", "fix_explanation", "fail_q1", "fail_q2", "fail_q3", "hold"]:
        w(f"| {VERDICT_KO[v]} | {ga[v]} | {gb[v]} |")
    w(f"\n**묶음 질문 (15묶음):** 두 판정이 같은 것 {bundle['같음']}, 갈린 것 {bundle['갈림']}. 같은 것 중 \"예\" {bundle['예']}, \"아니요\" {bundle['아니요']}.\n")
    w("### 문제 풀기, 풀이 기록 정리 (각 15개)\n")
    w("| 작업 | 둘 다 통과 | 둘 다 탈락 | 갈림 |\n|---|---|---|---|")
    for t in ("solve", "organize"):
        c = task_tally[t]
        w(f"| {TASK_KO[t]} | {c['둘 다 통과']} | {c['둘 다 탈락']} | {c['갈림']} |")
    w("")

    w("## 예전 판정과 비교 (문제 만들기)\n")
    w("예전 판정은 [모델 단독 기록 (1차)](model-baseline-items.md)에서 Claude 한 모델이 기준 없이 매긴 것이다. 문제 풀기와 기록 정리는 길이 제한을 올려 다시 돌린 출력이라 예전 판정과 같은 출력이 아니므로 비교하지 않는다.\n")
    same = sum(1 for c in changes if c[2] == c[3])
    w(f"45개 중 예전과 같은 판정 {same}개, 바뀐 판정 {len(changes) - same}개. 갈래(쓴다 / 버린다)가 바뀐 것은 굵게 표시한다.\n")
    w("| 번호 | 원본 · 실행 · 문제 | 예전 판정 | 지금 판정 | 예전 메모 |\n|---|---|---|---|---|")
    for r, n, o, nw, note in changes:
        if o == nw:
            continue
        flip = o.split(" ")[0] != nw.split(" ")[0]
        f = (lambda s: f"**{s}**") if flip else (lambda s: s)
        w(f"| {r['id']} | {r['problem_id']} · {r['run']} · {n} | {f(o)} | {f(nw)} | {note} |")
    w("")
    doc.write_text("\n".join(L), encoding="utf-8")
    print(f"{doc}: 갈림 {len(split)}, 보류 {len(hold)}, 확인 {len(sample)}+{sum(map(len, so_sample.values()))}, 바뀐 판정 {len(changes) - same}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("eval/blind-1"))
    ap.add_argument("--doc", type=Path, default=Path("../docs/model-baseline-regrade-1.md"))
    a = ap.parse_args()
    main(a.out, a.doc)
