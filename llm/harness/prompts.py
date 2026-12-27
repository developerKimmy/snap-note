"""단계별 프롬프트. 각 함수는 (system, user)를 돌려준다.

분석과 생성은 입력의 result(wrong / no_basis / weak_basis)에 따라 묻는 것이 다르다.
분석은 my_reason(사용자가 쓴 풀이 기록 원문)을 point와 gap으로 정리하는 단계다.
"""

import json

# result별로 학생 상태를 설명하는 말과, 분석의 gap에 적을 것, 생성에서 노릴 것.
CASES = {
    "wrong": {
        "student": "학생은 오답 ({mine}) {mine_word}를 골랐다.\n학생의 풀이 기록:\n{reason}",
        "gap": "학생의 답이 왜 틀렸는지와 학생이 빠진 함정",
        "target": "오답 하나는 학생이 빠진 함정(분석의 gap)과 같은 종류로 만든다.",
    },
    "no_basis": {
        "student": "학생은 정답을 골랐지만 근거 없이 골랐다.\n학생의 풀이 기록:\n{reason}",
        "gap": "학생이 몰랐던 규칙",
        "target": "그 규칙을 알아야만 풀 수 있게 만들고, 오답들은 규칙을 모르면 고르기 쉬운 것으로 만든다.",
    },
    "weak_basis": {
        "student": "학생은 정답을 골랐지만 근거가 틀렸거나 부족했다.\n학생의 풀이 기록:\n{reason}",
        "gap": "학생의 풀이 방법이 왜 부족한지와, 그 방법으로만 풀면 어떤 보기를 잘못 고르게 되는지",
        "target": "학생의 풀이 방법(분석의 gap)으로만 풀면 오답을 고르게 되는 문제를 만든다. 그 방법으로 고른 보기는 정답이 아니어야 한다.",
    },
}


def _show(q: dict) -> str:
    choices = "\n".join(f"({k}) {v}" for k, v in sorted(q["choices"].items()))
    return f"{q['question']}\n{choices}"


def _feedback(reasons: list[str]) -> str:
    if not reasons:
        return ""
    lines = "\n".join(f"- {r}" for r in reasons)
    return f"\n\n이전 출력이 아래 이유로 통과하지 못했다. 이번에는 고쳐서 출력한다.\n{lines}"


def analyze(p: dict, feedback: list[str]) -> tuple[str, str]:
    case = CASES[p["result"]]
    student = case["student"].format(
        mine=p["my_answer"],
        mine_word=p["choices"][p["my_answer"]],
        reason=p.get("my_reason") or "(없음)",
    )
    system = "너는 토익 Part 5 문법·어휘 문제를 분석하는 선생님이다. JSON만 출력한다."
    user = f"""학생이 푼 문제와 풀이 기록을 보고, 학생에게 다시 낼 문제의 기준을 정리한다.
풀이 기록은 학생이 해설을 본 뒤에 쓴 것일 수 있다. 기록에 맞는 내용이 있으면 그대로 써도 된다.

[문제]
{_show(p)}

정답: ({p['correct_answer']}) {p['choices'][p['correct_answer']]}
{student}

아래 형식의 JSON만 출력한다. 모든 값은 한국어로 짧게 쓴다.
{{
  "point": "이 문제가 묻는 문법·어휘 포인트 (한 문장)",
  "why_correct": "정답이 맞는 이유",
  "gap": "{case['gap']}"
}}{_feedback(feedback)}"""
    return system, user


def generate(
    p: dict, analysis: dict, existing: list[str], feedback: list[str]
) -> tuple[str, str]:
    case = CASES[p["result"]]
    system = "너는 토익 Part 5 문제를 만드는 출제자다. JSON만 출력한다."
    made = "\n".join(f"- {q}" for q in existing)
    user = f"""학생이 푼 원본 문제와 같은 포인트를 묻는 새 문제를 하나 만든다.

[원본 문제]
{_show(p)}
정답: ({p['correct_answer']}) {p['choices'][p['correct_answer']]}

[분석]
{json.dumps(analysis, ensure_ascii=False, indent=2)}

[규칙]
- 원본과 같은 문법·어휘 포인트를 묻되, 문장과 단어는 원본과 다르게 만든다.
- 문장은 자연스러운 비즈니스 영어로 쓰고, 빈칸은 ___ 하나만 둔다.
- 보기는 A, B, C, D 네 개이고, 빈칸에 넣었을 때 문법적으로 맞는 보기는 정답 하나뿐이어야 한다.
- {case['target']}
- explanation은 한국어로 쓰고, A~D 같은 기호 대신 보기 단어로 설명한다.
- 아래 문장들과 다른 문장을 만든다.
{made}

아래 형식의 JSON만 출력한다.
{{
  "question": "빈칸 ___ 이 하나 있는 영어 문장",
  "choices": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
  "correct_answer": "A, B, C, D 중 하나",
  "explanation": "정답이 맞고 나머지가 틀린 이유"
}}{_feedback(feedback)}"""
    return system, user


def verify(q: dict) -> tuple[str, str]:
    system = "너는 토익 Part 5 문제를 푸는 꼼꼼한 수험생이다. JSON만 출력한다."
    user = f"""아래 문제를 푼다. 각 보기를 빈칸에 넣어 보고 문법적으로 맞는지 판단한 다음,
빈칸에 넣어도 문법적으로 맞는 보기를 모두 possible에 넣고, 가장 알맞은 하나를 answer에 넣는다.

[문제]
{_show(q)}

아래 형식의 JSON만 출력한다. reasons는 한국어로 짧게 쓴다.
{{
  "reasons": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
  "possible": ["답이 될 수 있는 보기 기호들"],
  "answer": "A, B, C, D 중 하나"
}}"""
    return system, user
